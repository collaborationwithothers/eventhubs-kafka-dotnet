"""The local rehearsal of a consumer scenario: `phase.py rehearse`.

The rehearsal runs one repeat of every configuration of C01, C03, C10, C04, C02, C07, C14 or K02 with the live repeat code
(consumer_repeat.py) and a local command emulator in place of Phase.run. For K02 the emulator also writes each member's cgroup files
from its rendered limits (plan k02-run 3E.2). K03 is the exception: it rehearses the K03 memory smoke (k03_memory_smoke.py, plan
k03-memory-smoke 3B.6), not a scenario, as one configuration named C0 with the inputs of scenario K03, phase C0; its members' cgroup
files also hold static memory.current, memory.peak and memory.events.
The emulator renders each Job with the real chart
and `helm`, then starts the Job's container as a local process: a rehearsal host class of a test project (plan for issue 736,
section 5.3) that runs the production worker against a local SASL_SSL Kafka broker, with a file store in place of Azure Blob.

It tests the harness and the design of a scenario. It never tests Event Hubs or Kubernetes, and its result is never evidence.
The contract is the plan for issue 736, revision r4, sections 5.4 to 5.7. docs/operations/rehearsal.md describes it for operators.
"""
import importlib.util
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

SUPPORTED = ("C01", "C03", "C10", "C04", "C02", "C07", "C14", "K02", "K03")
# The scenarios whose members read their limits from a cgroup (plan k02-run 3E.2; K03 from plan k03-memory-smoke 3B.6).
CGROUP_SCENARIOS = ("K02", "K03")
# Scenario -> (module file, evidence directory, evidence file) of the smoke a rehearsal of that scenario runs instead of a scenario
# (plan k03-memory-smoke 3B.6). The evidence directory and file are under the artifact directory. K02 has no entry: its rehearsal runs the scenario.
SMOKE_SCENARIOS = {"K03": ("k03_memory_smoke.py", "k03-memory-smoke", "k03-memory-smoke.json")}
MEMORY_STATIC_FILES = {"memory.current": "0\n", "memory.peak": "0\n",
                       "memory.events": "low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\noom_group_kill 0\n"}
CGROUP_VARIABLE = "PARCHWELL_REHEARSAL_CGROUP"  # the directory the rehearsal host's member reads as its cgroup root
CPU_PERIOD_MICROSECONDS = 100000
MEMORY_UNITS = {"Ki": 1024, "Mi": 1024 ** 2, "Gi": 1024 ** 3, "Ti": 1024 ** 4}
CPU_STAT_KEYS = ("usage_usec", "nr_periods", "nr_throttled", "throttled_usec")
BUILDS = ("Release", "Debug")
UNSUPPORTED_EXIT = 97  # the exit code the emulator returns for an argv it does not handle (R2.3)
# The three failure groups of section 5.5. Exit 2 stops the rehearsal before a broker starts; exit 1 is a failure during a configuration.
EXIT_BEFORE_START = 2
EXIT_DURING = 1
# A policy value of the plan, not a measurement (section 5.5): how long the broker has to log that it runs.
BROKER_READY_SECONDS = 120
BROKER_READY_LINE = "Transitioning from RECOVERY to RUNNING"
TOPIC_SECONDS = 120
TOPIC_NAME = "document-events"
TOPIC_PARTITIONS = 32  # infra/ephemeral/eventhubs.tf, document-events partition_count; consumer_repeat.py PARTITIONS
# The broker image of tests/Parchwell.Verifier.Tests/Component/OAuthKafkaFixture.cs; a test compares the two.
KAFKA_IMAGE = "confluentinc/cp-kafka:7.5.12@sha256:997883c60e6f1207fb5f779c7a8fdae57312a17f446fd5ea3eb8b73f52d4a1cf"
BROKER_PROPERTIES_PATH = "/tmp/rehearsal-broker.properties"
CLUSTER_ID = "4L6g3nShT-eMCtK--X86sw"
BROKER_COMMAND = (f"while [ ! -f {BROKER_PROPERTIES_PATH} ]; do sleep 0.1; done; "
                  f"kafka-storage format --ignore-formatted -t {CLUSTER_ID} -c {BROKER_PROPERTIES_PATH} && "
                  f"exec kafka-server-start {BROKER_PROPERTIES_PATH}")
# Worker name in the image reference -> (test project, host class), plan section 5.3.
HOSTS = {
    "loadgen": ("Parchwell.LoadGen.Tests", "Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost"),
    "enrichment": ("Parchwell.Enrichment.Tests", "Parchwell.Enrichment.Tests.Rehearsal.EnrichmentRehearsalHost"),
    "verifier": ("Parchwell.Verifier.Tests", "Parchwell.Verifier.Tests.Component.Rehearsal.VerifierRehearsalHost"),
}
CERTIFICATE_HOST = ("Parchwell.Verifier.Tests", "Parchwell.Verifier.Tests.Component.Rehearsal.RehearsalCertificateHost")
# Image references that match the chart schema's patterns (values.schema.json): 64 hex digits of one repeated digit per worker.
IMAGE_DIGITS = {"loadgen": "1", "verifier": "2", "enrichment": "3"}
IMAGE_REFERENCE = re.compile(r"^[^/ ]+/parchwell/(loadgen|verifier|enrichment)@sha256:[a-f0-9]{64}$")
CONTAINER_NAME = "enrichment-consumer"
LIFECYCLE = "infra/scripts/lifecycle/lifecycle.sh"
FIELD_PATHS = ("metadata.name", "metadata.uid", "spec.nodeName")
SYNTHETIC_CLIENT = "rehearsal-workload-client"
POD_SUFFIX_CHARACTERS = "abcdefghijklmnopqrstuvwxyz0123456789"
# The only variables a host inherits from the runner. A .NET host reads every variable as configuration, so anything else in an operator's
# shell (DOTNET_ENVIRONMENT, Kafka__*, ConsumerProcessing__*) could silently change the worker and make a local rehearsal differ from CI.
INHERITED_ENVIRONMENT = ("PATH", "HOME", "USER", "LOGNAME", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE", "DOTNET_ROOT", "DOTNET_CLI_HOME", "DOTNET_NOLOGO",
                         "DOTNET_CLI_TELEMETRY_OPTOUT")
_REPEAT_MODULE = []
_SMOKE_MODULES = {}


def repeat_module():
    """consumer_repeat.py loaded for its pause scripts: the emulator recognizes the scripts the live code sends, by equality."""
    if not _REPEAT_MODULE:
        spec = importlib.util.spec_from_file_location("parchwell_consumer_repeat_scripts", Path(__file__).with_name("consumer_repeat.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _REPEAT_MODULE.append(module)
    return _REPEAT_MODULE[0]


def load_smoke_module(scenario):
    """The smoke module of `scenario` in SMOKE_SCENARIOS, loaded by path as phase.py loads its smoke modules, once per process."""
    if scenario not in _SMOKE_MODULES:
        file = SMOKE_SCENARIOS[scenario][0]
        spec = importlib.util.spec_from_file_location("parchwell_" + file[:-3], Path(__file__).with_name(file))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _SMOKE_MODULES[scenario] = module
    return _SMOKE_MODULES[scenario]


def pod_time():
    """The time `date +%s.%N` prints: seconds and nine digits of nanoseconds since the epoch."""
    now = time.time_ns()
    return f"{now // 10**9}.{now % 10**9:09d}"


class Aborted(BaseException):
    """Raised by the emulator, in a rehearsal, on the first command after an unsupported one. It unwinds the repeat at once: the repeat code
    would otherwise poll for up to 30 minutes (the storage check) or 5 minutes (readiness) against commands that all fail."""


def stamp(moment):
    """A UTC time as RFC 3339 with milliseconds, the form pod_watch.py reads from a terminated state."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def pod_exit_code(returncode):
    """The exit code Kubernetes reports: 128 plus the signal number for a process ended by a signal."""
    return 128 - returncode if returncode < 0 else returncode


class HostProcess:
    """One local process that stands for the pod of a Job."""

    def __init__(self, job, worker, pod, uid, node, container, deadline, grace=None):
        self.job, self.worker, self.pod, self.uid, self.node, self.container = job, worker, pod, uid, node, container
        self.deadline = deadline
        self.grace = grace  # the rendered Job's terminationGracePeriodSeconds, or None when the Job renders none
        self.deleted_at = None  # set by the pod delete form
        self.grace_timer = None
        self.watch = None  # the emulated watch of this pod, when the repeat started one
        self.on_finish = None  # called once, inside finish(), when the end time is set: the emulated watch records the end there
        self.finish_lock = threading.Lock()
        self.process = None
        self.stdout = None
        self.stderr = None
        self.started_at = datetime.now(timezone.utc)
        self.finished_at = None
        self.ended_by_deadline = False
        self.timer = None

    def running(self):
        return self.process.poll() is None

    def finish(self):
        """Read the exit status once and record the end time with it. Returns the return code, or None while the process runs."""
        code = self.process.poll()
        with self.finish_lock:
            if code is not None and self.finished_at is None:
                self.finished_at = datetime.now(timezone.utc)
                if self.on_finish is not None:
                    self.on_finish(self)
        return code


class EmulatedWatch:
    """Stands in for `pod_watch.Watch` in a rehearsal: the events of one local pod, with the attributes the repeat code reads.

    The emulator appends the events itself, under its lock, as the pod is deleted and ends. `received_at` is the runner time of the append,
    as the live watch stamps the time at which an event was complete.
    """

    def __init__(self, lock):
        self.events = []
        self.started = True
        self.malformed = False
        self.lock = lock

    def add(self, kind, document):
        with self.lock:
            self.events.append({"type": kind, "object": document, "received_at": datetime.now(timezone.utc)})

    def stop(self):
        pass


class EmulatedLogStream:
    """Stands in for `pod_watch.LogStream` in a rehearsal: it creates its file and, when stopped, fills it with the host's stdout and stderr."""

    def __init__(self, path, host):
        self.path = Path(path)
        self.host = host
        self.started = False
        self.stopped = False
        descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.close(descriptor)
        self.started = True

    def stop(self):
        if self.stopped:
            return
        self.stopped = True
        if self.host is not None:
            self.path.write_bytes(self.host.stdout.read_bytes() + self.host.stderr.read_bytes())


class Emulator:
    """Answers the argv lists that Phase and ConsumerRepeats issue for one configuration, as Phase.run does (plan section 5.6)."""

    def __init__(self, repo, directory, build, bootstrap, certificate_path, host_command=None):
        self.repo = Path(repo)
        self.directory = Path(directory)  # <root>/<configuration>
        self.build = build
        self.bootstrap = bootstrap
        self.certificate_path = certificate_path
        self.inherited = INHERITED_ENVIRONMENT
        if host_command is not None:
            self.host_command = host_command
        self.processes = {}  # job name -> its latest HostProcess; `kubectl delete job` forgets it
        self.unsupported = []
        self.abort_after_unsupported = False
        self.closed = False  # set when the configuration ends or the runner is told to stop: no command runs and no host starts afterwards
        self.started = []  # every host process this emulator started, for the cleanup check
        self.lock = threading.RLock()
        self.store = self.directory / "store"
        self.artifacts = self.directory / "artifacts"

    # -- the entry point of Phase.run ----------------------------------------------------------------------------

    def run(self, args, seconds, output=None, maximum=4 * 1024 * 1024):
        """Return the exit code the live command would return. An argv that no form below matches returns 97 and is recorded."""
        args = [str(item) for item in args]
        if self.closed or (self.abort_after_unsupported and self.unsupported):
            raise Aborted()
        try:
            code, content = self.dispatch(args, seconds)
        except Exception as error:  # a defect of the emulator must fail the command, not the repeat code that issued it
            print(f"rehearsal emulator error: {type(error).__name__}: {error}", file=sys.stderr, flush=True)
            code, content = 1, b""
        if code == UNSUPPORTED_EXIT:
            with self.lock:
                self.unsupported.append(args)
            print("rehearsal_command_unsupported: " + " ".join(args), file=sys.stderr, flush=True)
        if output is not None:
            Path(output).write_bytes(content[:maximum] if isinstance(content, bytes) else content.encode()[:maximum])
        return code

    def dispatch(self, args, seconds):
        head = args[:2]
        if args[:3] == ["helm", "template", "parchwell"] and len(args) == 6 and args[3] == "charts/parchwell" and args[4] == "--values":
            return self.helm_template(args[5], seconds)
        if head == ["kubectl", "apply"] and len(args) == 5 and args[2] == "-f" and args[4] == "--request-timeout=30s":
            return self.apply(Path(args[3])), b""
        if head == ["bash", LIFECYCLE] and len(args) == 5 and args[2] == "wait-job" and re.fullmatch(r"[1-9][0-9]*", args[4]):
            return self.wait_job(args[3], int(args[4])), b""
        if head == ["bash", LIFECYCLE] and len(args) in (4, 5) and args[2] == "collect-job":
            return self.collect_job(args[3], args[4] if len(args) == 5 else None), b""
        if (args[:4] == ["kubectl", "exec", "-n", "parchwell"] and len(args) in (12, 14) and args[5:11] == [
                "-c", CONTAINER_NAME, "--request-timeout=30s", "--", "bash", "-c"] and (len(args) == 12 or re.fullmatch(r"_ [0-9]{1,10}", " ".join(args[12:])))):
            return self.exec_pause(args[4], args[11], args[12:])
        if args[:3] == ["kubectl", "delete", "pod"] and len(args) == 8 and args[4:] == ["-n", "parchwell", "--wait=false", "--request-timeout=30s"]:
            return self.delete_pod(args[3]), b""
        if args[:3] == ["kubectl", "delete", "job"] and len(args) == 11 and args[4:] == [
                "-n", "parchwell", "--ignore-not-found", "--cascade=foreground", "--wait=true", "--timeout=90s", "--request-timeout=30s"]:
            return self.delete_job(args[3]), b""
        if (args[:5] == ["kubectl", "get", "pods", "-n", "parchwell"] and len(args) == 10 and args[5] == "-l" and args[6].startswith("job-name=")
                and args[7:] == ["-o", "json", "--request-timeout=30s"]):
            return 0, self.pods(args[6][len("job-name="):])
        if args[:2] == ["kubectl", "logs"] and len(args) == 6 and args[2].startswith("job/") and args[3:] == ["-n", "parchwell", "--request-timeout=30s"]:
            return self.logs(args[2][len("job/"):])
        if args[:3] == ["az", "storage", "blob"] and len(args) > 3 and args[3] in ("list", "show", "download"):
            handled = self.blob(args)
            if handled is not None:
                return handled
        return UNSUPPORTED_EXIT, b""

    # -- helm -----------------------------------------------------------------------------------------------------

    def helm_template(self, values, seconds):
        """Render for real with the pinned helm. Its stdout is the rendered manifest, as Phase.render expects."""
        result = subprocess.run(["helm", "template", "parchwell", "charts/parchwell", "--values", values], cwd=self.repo,
                                capture_output=True, timeout=max(1, seconds), check=False)
        sys.stderr.buffer.write(result.stderr)
        return result.returncode, result.stdout

    # -- Jobs and their processes ---------------------------------------------------------------------------------

    def job_of(self, path):
        """The one Job in a rendered file, or None."""
        documents = [document for document in yaml.safe_load_all(path.read_text(encoding="utf-8")) if isinstance(document, dict)]
        jobs = [document for document in documents if document.get("kind") == "Job"]
        return jobs[0] if len(jobs) == 1 else None

    def remap(self, value, job):
        """The path rewrites of plan section 5.6: `/app` is the host assembly's directory; `/work/...` is a new directory of this rehearsal."""
        if value.startswith("/work/"):
            target = self.directory / "work" / job / value[len("/work/"):]
            target.mkdir(parents=True, exist_ok=True)
            return str(target)
        return value

    @staticmethod
    def cpu_millicores(value):
        """The millicores of a rendered CPU quantity (`200m`, `1500m`, `2`, `0.5`), or None when it is not one."""
        text = str(value) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""
        found = re.fullmatch(r"([0-9]+)m|([0-9]+(?:\.[0-9]+)?)", text)
        if found is None:
            return None
        millicores = int(found.group(1)) if found.group(1) is not None else round(float(found.group(2)) * 1000)
        return millicores if millicores > 0 else None

    @staticmethod
    def memory_bytes(value):
        """The bytes of a rendered memory quantity (`4Gi`, `512Mi`, `1048576`), or None when it is not one."""
        text = str(value) if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
        found = re.fullmatch(r"([0-9]+)(Ki|Mi|Gi|Ti)?", text)
        if found is None:
            return None
        return int(found.group(1)) * MEMORY_UNITS.get(found.group(2), 1)

    def write_cgroup(self, label, container):
        """Plan k02-run 3E.2: the cgroup files of one K02 member host (a `--consumer-processing` container), from the limits of its rendered container.

        The host runs on the runner, whose own cgroup holds no limit of the member's, so the member's limits fidelity check would fail every
        repeat. The directory holds `cgroup.controllers` (empty), `cpu.max`, `memory.max` and `cpu.stat` with every counter 0. It returns the
        directory, or None, and writes nothing, when the container has no readable `resources.limits.cpu` or `resources.limits.memory`.
        For K03 (plan k03-memory-smoke 3B.6) the directory also holds static `memory.current`, `memory.peak` and `memory.events`
        (`MEMORY_STATIC_FILES`); a K02 directory holds exactly the four files above.
        """
        limits = ((container.get("resources") or {}).get("limits")) or {}
        millicores = self.cpu_millicores(limits.get("cpu"))
        memory = self.memory_bytes(limits.get("memory"))
        if millicores is None or memory is None:
            return None
        target = self.directory / "private" / "cgroup" / label
        target.mkdir(parents=True, exist_ok=True)
        (target / "cgroup.controllers").write_text("", encoding="utf-8")
        (target / "cpu.max").write_text(f"{millicores * CPU_PERIOD_MICROSECONDS // 1000} {CPU_PERIOD_MICROSECONDS}\n", encoding="utf-8")
        (target / "memory.max").write_text(f"{memory}\n", encoding="utf-8")
        (target / "cpu.stat").write_text("".join(f"{key} 0\n" for key in CPU_STAT_KEYS), encoding="utf-8")
        if os.environ.get("PARCHWELL_SCENARIO") == "K03":
            for name, text in MEMORY_STATIC_FILES.items():
                (target / name).write_text(text, encoding="utf-8")
        return target

    def apply(self, path):
        job = self.job_of(path)
        if job is None:
            return 1
        name = job["metadata"]["name"]
        spec = job["spec"]
        container = spec["template"]["spec"]["containers"][0]
        found = IMAGE_REFERENCE.match(container["image"])
        if found is None:
            return 1
        worker = found.group(1)
        with self.lock:
            if self.closed:
                return 1
            existing = self.processes.get(name)
            if existing is not None and existing.running():
                return 1
            pod = name + "-" + "".join(secrets.choice(POD_SUFFIX_CHARACTERS) for _ in range(5))
            grace = spec["template"]["spec"].get("terminationGracePeriodSeconds")  # the chart renders it at _consumer.tpl line 48
            host = HostProcess(name, worker, pod, str(uuid.uuid4()), "rehearsal-node", container["name"], int(spec["activeDeadlineSeconds"]),
                               grace if isinstance(grace, int) and not isinstance(grace, bool) and grace > 0 else None)
            assembly = self.assembly(worker)
            environment = {key: os.environ[key] for key in self.inherited if key in os.environ}
            fields = {"metadata.name": host.pod, "metadata.uid": host.uid, "spec.nodeName": host.node}
            for item in container.get("env") or []:
                if "value" in item:
                    value = str(item["value"])
                    environment[item["name"]] = str(assembly.parent) if value == "/app" else self.remap(value, name)
                else:
                    environment[item["name"]] = fields[item["valueFrom"]["fieldRef"]["fieldPath"]]
            environment.update(
                PARCHWELL_REHEARSAL_HOST="1", PARCHWELL_REHEARSAL_BOOTSTRAP=self.bootstrap, PARCHWELL_REHEARSAL_CA=str(self.certificate_path),
                PARCHWELL_REHEARSAL_STORE=str(self.store), PARCHWELL_REHEARSAL_ARGS=json.dumps(container.get("args") or []))
            logs = self.directory / "logs"
            logs.mkdir(parents=True, exist_ok=True)
            sequence = len(list(logs.glob(f"{name}.*.stdout")))
            if os.environ.get("PARCHWELL_SCENARIO") in CGROUP_SCENARIOS and container.get("args") == ["--consumer-processing"]:
                cgroup = self.write_cgroup(f"{name}.{sequence}", container)
                if cgroup is not None:
                    environment[CGROUP_VARIABLE] = str(cgroup)
            host.stdout = logs / f"{name}.{sequence}.stdout"
            host.stderr = logs / f"{name}.{sequence}.stderr"
            argv = self.host_command(worker, assembly)
            with host.stdout.open("wb") as out, host.stderr.open("wb") as err:
                # A new session gives the process its own group, so the deadline and `kubectl delete job` end it with everything it started.
                host.process = subprocess.Popen(argv, cwd=self.repo, env=environment, stdout=out, stderr=err, start_new_session=True)
            host.timer = threading.Timer(host.deadline, self.deadline_kill, args=(host,))
            host.timer.daemon = True
            host.timer.start()
            self.processes[name] = host
            self.started.append(host)
        return 0

    def assembly(self, worker):
        project, _ = HOSTS[worker]
        return self.repo / "tests" / project / "bin" / self.build / "net10.0" / f"{project}.dll"

    def host_command(self, worker, assembly):
        return ["dotnet", str(assembly), "-class", HOSTS[worker][1], "-noColor"]

    def deadline_kill(self, host):
        """The Job's activeDeadlineSeconds passed: end the process with SIGKILL (R2.5)."""
        if host.running():
            host.ended_by_deadline = True
            self.kill(host)

    def kill(self, host):
        if host.process is not None and host.process.poll() is None:
            try:
                os.killpg(host.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if host.process is not None:
            host.process.wait()
            host.finish()
        if host.timer is not None:
            host.timer.cancel()
        if host.grace_timer is not None:
            host.grace_timer.cancel()

    def wait_job(self, job, seconds):
        """0 when the process ended with exit 0; 1 when it ended otherwise; 124 when it still runs after `seconds` (plan section 5.6)."""
        with self.lock:
            host = self.processes.get(job)
        if host is None:
            return 124
        try:
            host.process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            return 124
        host.finish()
        return 0 if host.process.returncode == 0 and not host.ended_by_deadline else 1

    def collect_job(self, job, label):
        with self.lock:
            host = self.processes.get(job)
        if host is None:
            return 1
        destination = self.artifacts / (label or job)
        destination.mkdir(parents=True, exist_ok=True)
        for kind, source in (("stdout", host.stdout), ("stderr", host.stderr)):
            shutil.copyfile(source, destination / f"{host.pod}.containers.{host.container}.{kind}.log")
        return 0

    def delete_job(self, job):
        with self.lock:
            host = self.processes.pop(job, None)
        if host is not None:
            self.kill(host)
        return 0

    def pod_object(self, host, code):
        """The pod `kubectl get pods -o json` lists for the host's process: Running when `code` is None, otherwise ended with that return code.

        It reads no process state itself, so a caller that holds a lock never waits on `HostProcess.finish`.
        """
        if code is None:
            phase = "Running"
            state = {"running": {"startedAt": stamp(host.started_at)}}
        else:
            code = pod_exit_code(code)
            phase = "Succeeded" if code == 0 else "Failed"
            state = {"terminated": {"exitCode": code, "startedAt": stamp(host.started_at), "finishedAt": stamp(host.finished_at),
                                    "reason": "Completed" if code == 0 else "Error"}}
        metadata = {"name": host.pod, "uid": host.uid}
        if host.deleted_at is not None and code is None:
            # The pod delete form has named this pod: the live API server sets the deletion time and grace period, which the C07 overlap read
            # (consumer_repeat.first_instance_running) and the C02 and C07 stop watch both see.
            metadata["deletionTimestamp"] = stamp(host.deleted_at + timedelta(seconds=host.grace))[:19] + "Z"
            metadata["deletionGracePeriodSeconds"] = host.grace
        return {"metadata": metadata, "spec": {"nodeName": host.node},
                "status": {"phase": phase, "containerStatuses": [{"name": host.container, "state": state}]}}

    def pods(self, job):
        with self.lock:
            host = self.processes.get(job)
        if host is None:
            return json.dumps({"items": []}).encode()
        return json.dumps({"items": [self.pod_object(host, host.finish())]}).encode()

    def logs(self, job):
        """The container log: what `kubectl logs` prints, which is the container's standard output and standard error."""
        with self.lock:
            host = self.processes.get(job)
        if host is None:
            return 1, b""
        return 0, host.stdout.read_bytes() + host.stderr.read_bytes()

    # -- the pod delete of the C18 stop, emulated ---------------------------------------------------------------------

    def delete_pod(self, pod):
        """`kubectl delete pod <pod> --wait=false`: SIGTERM to the local process now, SIGKILL to its group when the rendered grace has passed.

        Returns 0 at once, as the live command does with --wait=false, and 1 when no running host has that pod name or the Job rendered no
        grace period. The Job stays in `processes`, so the repeat's wait, collection and Job delete find it, as they find a pod that ended.
        """
        with self.lock:
            host = next((item for item in self.processes.values() if item.pod == pod and item.running()), None)
            if host is None or host.grace is None:
                return 1
            if host.deleted_at is not None:
                return 0  # a pod that is already being deleted: the live command succeeds, and nothing starts twice
            host.deleted_at = datetime.now(timezone.utc)
            if host.watch is not None:
                host.watch.add("MODIFIED", self.pod_object(host, None))
            host.grace_timer = threading.Timer(host.grace, self.grace_kill, args=(host,))
            host.grace_timer.daemon = True
            host.grace_timer.start()
        try:
            os.kill(host.process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        return 0

    def grace_kill(self, host):
        """The grace period passed with the process still running: SIGKILL to its group, as the kubelet kills the container."""
        if host.running():
            self.kill(host)

    def start_watch(self, args):
        """The emulated `kubectl get pod <pod> --watch --output-watch-events`: one MODIFIED event when the process ends, one when it is deleted."""
        watch = EmulatedWatch(self.lock)
        pod = args[3] if len(args) > 3 else None
        with self.lock:
            host = next((item for item in self.processes.values() if item.pod == pod), None)
        if host is None:
            watch.started = False
            return watch
        with host.finish_lock:  # finish() holds it while it calls on_finish, so the end is recorded once, here or there
            host.watch = watch
            host.on_finish = lambda ended: watch.add("MODIFIED", self.pod_object(ended, ended.process.poll()))
            if host.finished_at is not None:
                host.on_finish(host)
        return watch

    def start_log(self, args, path):
        """The emulated `kubectl logs -f <pod>`: a file that holds the host's standard output and error once the stream is stopped."""
        pod = args[5] if len(args) > 5 else None
        with self.lock:
            host = next((item for item in self.processes.values() if item.pod == pod), None)
        return EmulatedLogStream(path, host)

    def exec_pause(self, pod, script, rest):
        """The C04 phase C1 pause and resume (decision 7444769639): the one `kubectl exec` the emulator handles.

        The live scripts find the subject's process in /proc by its command line, print its PID and the pod's time, and send SIGSTOP or SIGCONT.
        Here the process is the local host of the Job with that pod name. The local host is not started as `dotnet /app/Parchwell.Enrichment.dll`,
        so the matcher of the live scripts is not exercised; the exit codes follow the scripts (3 when no process matches). Any other exec is unsupported.
        """
        module = repeat_module()
        with self.lock:
            host = next((item for item in self.processes.values() if item.pod == pod and item.running()), None)
        if script in (module.STOP_SCRIPT, module.CONT_ANY_SCRIPT) and not rest:
            signal_number = signal.SIGSTOP if script == module.STOP_SCRIPT else signal.SIGCONT
            if host is None:
                return 3, b""
            output = f"{host.process.pid}\n{pod_time()}\n"
        elif script == module.CONT_SCRIPT and len(rest) == 2:
            signal_number = signal.SIGCONT
            if host is None or host.process.pid != int(rest[1]):
                return 3, b""
            output = pod_time() + "\n"
        else:
            return UNSUPPORTED_EXIT, b""
        try:
            os.kill(host.process.pid, signal_number)
        except ProcessLookupError:
            return 1, b""
        return 0, output.encode()

    # -- the blob store ---------------------------------------------------------------------------------------------

    def blob(self, args):
        """The four `az storage blob` forms of consumer_repeat.poll, Phase.download_blob and the K02 smoke's range read, answered from the file store.

        The forms are list, show, download with `--if-match`, and download with an inclusive `--start-range` and `--end-range`.
        """
        options = {}
        words = iter(args[4:])
        for word in words:
            if not word.startswith("-") or word in options:
                return None
            if word == "--only-show-errors":  # the one option of these commands that takes no value
                options[word] = ""
                continue
            value = next(words, None)
            if value is None:
                return None
            options[word] = value
        if options.get("--auth-mode") != "login" or "--container-name" not in options:
            return None
        container = self.store / options["--container-name"]
        if args[3] == "list" and set(options) == {"--account-name", "--container-name", "--prefix", "--auth-mode", "--num-results", "--only-show-errors", "-o"}:
            prefix = options["--prefix"]
            names = sorted(path.relative_to(container).as_posix() for path in container.rglob("*") if path.is_file()) if container.is_dir() else []
            names = [name for name in names if name.startswith(prefix)][:int(options["--num-results"])]
            return 0, json.dumps([{"name": name} for name in names]).encode()
        if args[3] == "show" and set(options) == {"--account-name", "--container-name", "--name", "--auth-mode", "--query", "--only-show-errors", "-o"}:
            path = container / options["--name"]
            if options["--query"] != "properties" or not path.is_file():
                return 1, b""
            info = path.stat()
            return 0, json.dumps({"contentLength": info.st_size, "etag": f"{info.st_mtime_ns:x}-{info.st_size:x}"}).encode()
        if args[3] == "download" and set(options) == {"--account-name", "--container-name", "--name", "--file", "--auth-mode", "--if-match", "--overwrite",
                                                       "--only-show-errors", "-o"}:
            path = container / options["--name"]
            info = path.stat() if path.is_file() else None
            if info is None or options["--if-match"] != f"{info.st_mtime_ns:x}-{info.st_size:x}":
                return 1, b""
            shutil.copyfile(path, options["--file"])
            return 0, b""
        if args[3] == "download" and set(options) == {"--account-name", "--container-name", "--name", "--file", "--auth-mode", "--start-range", "--end-range",
                                                       "--overwrite", "--only-show-errors", "-o"}:
            path = container / options["--name"]
            start, end = options["--start-range"], options["--end-range"]
            if not path.is_file() or not (start.isascii() and start.isdecimal() and end.isascii() and end.isdecimal()):
                return 1, b""
            data = path.read_bytes()
            if not int(start) <= int(end) < len(data):
                return 1, b""
            Path(options["--file"]).write_bytes(data[int(start):int(end) + 1])  # both ends inclusive, as `az` documents
            return 0, b""
        return None

    # -- cleanup ------------------------------------------------------------------------------------------------------

    def stop_all(self):
        """R2.4: no host process of this configuration remains, and none starts afterwards."""
        with self.lock:
            self.closed = True
            hosts = list(self.processes.values())
            self.processes.clear()
        for host in hosts:
            self.kill(host)


class Rehearsal:
    """The rehearsal of one scenario: its configurations in order, each against a fresh broker (R2.1)."""

    def __init__(self, phase_class, scenarios, repo=None):
        self.phase_class = phase_class
        self.scenarios = scenarios  # SCENARIOS of phase.py: scenario -> {phase: configuration}
        self.repo = Path(repo) if repo else Path(os.environ.get("PARCHWELL_REPOSITORY", Path(__file__).resolve().parents[3])).resolve()
        self.report = None
        self.failure = None
        self.emulator_class = Emulator  # a test supplies an emulator with a scripted helm
        self.emulators = []

    # -- docker and the processes it needs, replaced by tests --------------------------------------------------------------

    def docker(self, args, timeout=120):
        """Run `docker <args>` and return the completed process; a missing or hung docker is a failed command."""
        try:
            return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            return subprocess.CompletedProcess(["docker", *args], 125, "", type(error).__name__)

    def host_assembly(self, project, build):
        return self.repo / "tests" / project / "bin" / build / "net10.0" / f"{project}.dll"

    def certificate_exit(self, directory, build):
        try:
            return self.run_certificate_host(directory, build)
        except (OSError, subprocess.TimeoutExpired):
            return -1

    def run_certificate_host(self, directory, build):
        project, host = CERTIFICATE_HOST
        environment = {key: os.environ[key] for key in INHERITED_ENVIRONMENT if key in os.environ}
        environment.update(PARCHWELL_REHEARSAL_HOST="1", PARCHWELL_REHEARSAL_CERTIFICATE_DIR=str(directory))
        result = subprocess.run(["dotnet", str(self.host_assembly(project, build)), "-class", host, "-noColor"], cwd=self.repo, env=environment,
                                capture_output=True, timeout=300, check=False)
        return result.returncode

    def free_port(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            return probe.getsockname()[1]

    def source_commit(self):
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True, check=True)
        return result.stdout.strip()

    # -- the run -------------------------------------------------------------------------------------------------------------

    def run(self):
        selected = os.environ.get("PARCHWELL_SCENARIO", "")
        root_text = os.environ.get("PARCHWELL_REHEARSAL_ROOT", "")
        build = os.environ.get("PARCHWELL_REHEARSAL_BUILD", "")
        if not root_text or build not in BUILDS:
            print("missing or invalid PARCHWELL_REHEARSAL_ROOT or PARCHWELL_REHEARSAL_BUILD", file=sys.stderr)
            return EXIT_BEFORE_START
        root = Path(root_text).resolve()
        if root.exists() and (not root.is_dir() or any(root.iterdir())):
            return self.stop_early("rehearsal_root_not_empty", selected, None)  # checked first: no report may overwrite an earlier rehearsal's
        if selected not in SUPPORTED:
            return self.stop_early("rehearsal_scenario_unsupported", selected, root)
        root.mkdir(parents=True, exist_ok=True)
        self.report = {"schema_version": 1, "scenario": selected, "source_commit": self.source_commit(), "configurations": [], "result": "fail",
                       "failure": None}
        previous = signal.signal(signal.SIGTERM, self.terminated)
        try:
            return self.rehearse(selected, root, build)
        finally:
            signal.signal(signal.SIGTERM, previous)

    def terminated(self, _number, _frame):
        """SIGTERM: close every emulator first, so a thread of the repeat code cannot start another host while the main thread unwinds."""
        for emulator in self.emulators:
            emulator.closed = True
        raise SystemExit(143)

    def stop_early(self, name, selected, root):
        print(name, file=sys.stderr)
        if root is not None:
            root.mkdir(parents=True, exist_ok=True)
            self.write_report({"schema_version": 1, "scenario": selected, "source_commit": self.source_commit(), "configurations": [],
                               "result": "fail", "failure": name})
        return EXIT_BEFORE_START

    def write_report(self, report):
        root = Path(os.environ["PARCHWELL_REHEARSAL_ROOT"]).resolve()
        (root / "rehearsal-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    def fail(self, name, code):
        self.failure = name
        self.report["failure"] = name
        self.report["result"] = "fail"
        self.write_report(self.report)
        print(name, file=sys.stderr)
        return code

    def rehearse(self, selected, root, build):
        if self.docker(["version"]).returncode != 0:
            return self.fail("rehearsal_docker_unavailable", EXIT_BEFORE_START)
        projects = {project for project, _ in [*HOSTS.values(), CERTIFICATE_HOST]}
        if any(not self.host_assembly(project, build).is_file() for project in projects):
            return self.fail("rehearsal_host_assembly_missing", EXIT_BEFORE_START)
        certificate = root / "certificate"
        certificate.mkdir()
        if self.certificate_exit(certificate, build) != 0 or not (certificate / "key.pem").is_file() or not (certificate / "ca.pem").is_file():
            return self.fail("rehearsal_certificate_failed", EXIT_BEFORE_START)
        phases = self.phases(selected)
        for number, phase_name in enumerate(phases):
            entry = self.configuration(selected, phase_name, root, build, certificate)
            self.report["configurations"].append(entry)
            if self.failure is not None:
                for later in phases[number + 1:]:
                    self.report["configurations"].append(self.entry(later, "not_run"))
                break
        counted = all(item["outcome"] == "counted" for item in self.report["configurations"])
        self.report["result"] = "pass" if counted and self.failure is None else "fail"
        self.report["failure"] = self.failure
        self.write_report(self.report)
        if self.failure is not None:
            print(self.failure, file=sys.stderr)
        print(f"rehearsal {selected} result={self.report['result']}")
        return 0 if self.report["result"] == "pass" else EXIT_DURING

    def phases(self, selected):
        """The scenario's phases in the order of SCENARIOS in phase.py, except that a scenario in SMOKE_SCENARIOS rehearses its smoke as phase C0 only
        until its rehearsal pull request replaces the smoke (plan k03-run 3C.7; plan k02-run 3C.6)."""
        if selected in SMOKE_SCENARIOS:
            return ["C0"]
        return list(self.scenarios[selected])

    @staticmethod
    def entry(configuration, outcome, verify_wait=None, root_status=None, consumer_status=None, reasons=None):
        return {"configuration": configuration, "outcome": outcome, "verify_wait": verify_wait, "root_status": root_status,
                "consumer_status": consumer_status, "reasons": reasons}

    # -- one configuration ---------------------------------------------------------------------------------------------------

    def configuration(self, selected, phase_name, root, build, certificate):
        directory = root / phase_name
        for name in ("private", "artifacts", "store", "work", "broker", "logs"):
            (directory / name).mkdir(parents=True)
        run_id = "rh" + secrets.token_hex(6)
        container = f"parchwell-rehearsal-{run_id}"
        port = self.free_port()
        emulator = self.emulator_class(self.repo, directory, build, f"127.0.0.1:{port}", certificate / "ca.pem", self.host_command)
        emulator.abort_after_unsupported = True
        self.emulators.append(emulator)
        try:
            if not self.start_broker(directory, container, run_id, port, certificate):
                self.failure = "rehearsal_broker_not_ready"
                return self.entry(phase_name, "not_run")
            return self.repeat(selected, phase_name, directory, run_id, emulator)
        finally:
            emulator.stop_all()
            self.docker(["rm", "-f", container])

    def host_command(self, worker, assembly):
        """`dotnet <test assembly> -class <host class> -noColor`. The xunit runner prints colour codes ahead of a role line without -noColor.
        A test replaces this method to start a script in place of a host."""
        return ["dotnet", str(assembly), "-class", HOSTS[worker][1], "-noColor"]

    def start_broker(self, directory, container, run_id, port, certificate):
        properties = directory / "broker" / "broker.properties"
        properties.write_text(self.broker_properties(port, certificate), encoding="utf-8")
        properties.chmod(0o644)
        started = self.docker(["run", "-d", "--name", container, "-p", f"127.0.0.1:{port}:9093", "--entrypoint", "/bin/bash", KAFKA_IMAGE,
                               "-c", BROKER_COMMAND], timeout=600)
        if started.returncode != 0:
            return False
        # The properties file is copied in after the container starts; the container waits for it. There is no bind mount (R2.10).
        if self.docker(["cp", str(properties), f"{container}:{BROKER_PROPERTIES_PATH}"]).returncode != 0:
            return False
        end = time.monotonic() + BROKER_READY_SECONDS
        while time.monotonic() < end:
            logs = self.docker(["logs", container])
            if BROKER_READY_LINE in logs.stdout + logs.stderr:
                break
            time.sleep(1)
        else:
            return False
        created = self.docker(["exec", container, "kafka-topics", "--bootstrap-server", "localhost:9095", "--create", "--topic", TOPIC_NAME,
                               "--partitions", str(TOPIC_PARTITIONS), "--replication-factor", "1"], timeout=TOPIC_SECONDS)
        return created.returncode == 0

    @staticmethod
    def property_pem(text):
        return text.replace("\r", "").replace("\n", "\\n")

    def broker_properties(self, port, certificate):
        """The configuration of OAuthKafkaFixture.Configuration with the plan's replaced and added lines (section 5.7)."""
        key = self.property_pem((certificate / "key.pem").read_text(encoding="utf-8"))
        chain = self.property_pem((certificate / "ca.pem").read_text(encoding="utf-8"))
        lines = [
            "process.roles=broker,controller",
            "node.id=1",
            "controller.quorum.voters=1@localhost:9094",
            "listeners=OAUTH://:9093,CONTROLLER://:9094,BROKER://:9095",
            f"advertised.listeners=OAUTH://127.0.0.1:{port},BROKER://localhost:9095",
            "listener.security.protocol.map=OAUTH:SASL_SSL,CONTROLLER:PLAINTEXT,BROKER:PLAINTEXT",
            "inter.broker.listener.name=BROKER",
            "controller.listener.names=CONTROLLER",
            "log.dirs=/tmp/rehearsal-kafka-data",
            "offsets.topic.replication.factor=1",
            "offsets.topic.num.partitions=1",
            "transaction.state.log.replication.factor=1",
            "transaction.state.log.min.isr=1",
            "group.initial.rebalance.delay.ms=0",
            "auto.create.topics.enable=false",
            "num.partitions=1",
            "group.min.session.timeout.ms=6000",
            "group.max.session.timeout.ms=300000",
            "listener.name.oauth.sasl.enabled.mechanisms=OAUTHBEARER",
            "listener.name.oauth.oauthbearer.sasl.jaas.config=org.apache.kafka.common.security.oauthbearer.OAuthBearerLoginModule required;",
            "listener.name.oauth.oauthbearer.sasl.server.callback.handler.class="
            "org.apache.kafka.common.security.oauthbearer.internals.unsecured.OAuthBearerUnsecuredValidatorCallbackHandler",
            "listener.name.oauth.ssl.keystore.type=PEM",
            f"listener.name.oauth.ssl.keystore.key={key}",
            f"listener.name.oauth.ssl.keystore.certificate.chain={chain}",
            "listener.name.oauth.ssl.client.auth=none",
        ]
        return "\n".join(lines) + "\n"

    # -- the repeat -----------------------------------------------------------------------------------------------------------

    def write_inputs(self, selected, phase_name, directory, run_id):
        """The phase inputs that Phase.values and Phase.blob_host read (plan section 5.4), all synthetic."""
        private = directory / "private"
        digests = {worker: "sha256:" + digit * 64 for worker, digit in IMAGE_DIGITS.items()}
        images = {worker: {"digest": digest, "reference": f"rehearsal.invalid/parchwell/{worker}@{digest}"} for worker, digest in digests.items()}
        namespace = "rehearsal"
        accounts = {role: {"name": role, "client_id": SYNTHETIC_CLIENT, "subject": f"system:serviceaccount:parchwell:{role}"}
                    for role in ("loadgen", "verifier", "enrichment-consumer")}
        documents = {
            "phase.json": {"scenario": selected, "phase": phase_name, "configuration": self.scenarios[selected][phase_name],
                           "run_id": run_id, "source_commit": self.report["source_commit"], "images": images},
            "ephemeral-output.json": {
                "eventhubs": {"value": {"namespace_name": namespace, "bootstrap_servers": f"{namespace}.servicebus.windows.net:9093",
                                        "topics": {"events": TOPIC_NAME, "state": "document-state", "dlq": "document-events-dlq"}}},
                "blob": {"value": {"account_url": f"https://{namespace}.blob.core.windows.net",
                                   "containers": {"ledger": "ledger", "verifier": "verifier", "claim_check": "claim-check"}}},
                "private_endpoint_ips": {"value": {"eventhubs": "127.0.0.1", "blob": "127.0.0.1"}}},
            "persistent-output.json": {"application_insights_connection_string": {"value": "InstrumentationKey=00000000-0000-0000-0000-000000000000"}},
            "cluster-output.json": {"workload_identity": {"value": {"namespace": "parchwell", "service_accounts": accounts}}},
        }
        for name, document in documents.items():
            (private / name).write_text(json.dumps(document) + "\n", encoding="utf-8")
        status = {"phase": phase_name, "run_id": run_id, "modes": [], "candidate": None, "safety_stop": False}
        (directory / "artifacts" / "phase-status.json").write_text(json.dumps(status) + "\n", encoding="utf-8")

    def smoke(self, selected, phase):
        """The smoke object of `selected` for `phase`. A test replaces this method with a fake."""
        return load_smoke_module(selected).Smoke(phase, self.phase_class.run.__globals__["Failure"])

    def smoke_reasons(self, selected, directory):
        """`observed` for each observed trial and `not_attempted:<reason>` for the others, read from the evidence file; None without a file."""
        path = directory / "artifacts" / SMOKE_SCENARIOS[selected][1] / SMOKE_SCENARIOS[selected][2]
        if not path.is_file():
            return None
        try:
            trials = json.loads(path.read_text(encoding="utf-8"))["trials"]
            return ["observed" if trial["outcome"] == "observed" else f"not_attempted:{trial['reason']}" for trial in trials]
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def rehearse_smoke(self, selected, phase_name, directory, run_id, emulator):
        """Plan k03-memory-smoke 3B.6: run and collect the memory smoke against the emulator, with the phase inputs of K03 phase C0.

        It does not call prepare. The entry is counted when run and collect both return 0. Each member runs on the runner host without a
        memory limit, and its memory files are static, so a rehearsal is never evidence about K03.
        """
        self.write_inputs(selected, phase_name, directory, run_id)
        (directory / "private").chmod(0o700)
        (directory / "artifacts").chmod(0o700)
        os.environ.update(PARCHWELL_SCENARIO=selected, PARCHWELL_PRIVATE_DIRECTORY=str(directory / "private"),
                          PARCHWELL_ARTIFACT_DIRECTORY=str(directory / "artifacts"), PARCHWELL_REPOSITORY=str(self.repo))
        phase = self.phase_class()
        phase.run = emulator.run  # every external command goes to the emulator, as in repeat
        smoke = self.smoke(selected, phase)
        codes = []
        for command in (smoke.run, smoke.collect):
            try:
                codes.append(command())
            except Aborted:
                codes.append(None)  # the emulator met an argv it does not handle; the failure is recorded below
        if emulator.unsupported:
            self.failure = "rehearsal_command_unsupported"
        return self.entry(phase_name, "counted" if codes == [0, 0] else "not_counted", reasons=self.smoke_reasons(selected, directory))

    def repeat(self, selected, phase_name, directory, run_id, emulator):
        if selected in SMOKE_SCENARIOS:
            return self.rehearse_smoke(selected, phase_name, directory, run_id, emulator)
        self.write_inputs(selected, phase_name, directory, run_id)
        (directory / "private").chmod(0o700)
        (directory / "artifacts").chmod(0o700)
        os.environ.update(PARCHWELL_SCENARIO=selected, PARCHWELL_PRIVATE_DIRECTORY=str(directory / "private"),
                          PARCHWELL_ARTIFACT_DIRECTORY=str(directory / "artifacts"), PARCHWELL_REPOSITORY=str(self.repo))
        phase = self.phase_class()
        phase.run = emulator.run  # every external command goes to the emulator; the two watch and log starts below are replaced as well
        repeats = phase.consumer_repeats()
        repeats.start_watch = emulator.start_watch  # the stop of C02 reads a pod watch and a log stream, which no kubectl process supplies here
        repeats.start_log = emulator.start_log
        try:
            if repeats.storage_access():
                repeats.repeat(1)
        except Aborted:
            pass  # the emulator met an argv it does not handle; the failure is recorded below
        record = next((item for item in phase.state()["modes"] if item["mode"] == "verify" and item["repeat"] == 1), None)
        if emulator.unsupported:
            self.failure = "rehearsal_command_unsupported"
        if record is None:
            return self.entry(phase_name, "not_run")
        return self.judge(phase_name, record, directory, run_id)

    def judge(self, phase_name, record, directory, run_id):
        wait = record["wait"]
        result_path = directory / "store" / "verifier" / run_id / phase_name.upper() / "r1" / "result.json"
        root_status = consumer_status = None
        reasons = None  # null when result.json is absent (plan 5.4)
        if result_path.is_file():
            document = json.loads(result_path.read_text(encoding="utf-8"))
            root_status = document.get("status")
            consumer = document.get("consumer") or {}
            consumer_status = consumer.get("status")
            reasons = list(consumer.get("reasons") or document.get("reasons") or [])
        complete = root_status == "complete_valid" and consumer_status == "complete_valid"
        counted = wait == 0 and complete
        if wait == 0 and not complete or wait not in (0, None) and complete:
            self.failure = self.failure or "rehearsal_status_disagreement"
            counted = False
        return self.entry(phase_name, "counted" if counted else "not_counted", wait, root_status, consumer_status, reasons)
