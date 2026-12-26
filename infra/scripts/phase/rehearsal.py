"""The local rehearsal of a consumer scenario: `phase.py rehearse`.

The rehearsal runs one repeat of every configuration of C01, C03, C10, C04, C02, C07, C14, K02 or K03 with the live repeat code
(consumer_repeat.py) and a local command emulator in place of Phase.run. For K02 and K03 the emulator also writes each member's cgroup
files from its rendered limits (plan k02-run 3E.2); a K03 member's cgroup files also hold static memory.current, memory.peak and
memory.events (plan k03-run 3E.2).
The emulator renders each Job with the real chart
and `helm`, then starts the Job's container as a local process: a rehearsal host class of a test project (plan for issue 736,
section 5.3) that runs the production worker against a local SASL_SSL Kafka broker, with a file store in place of Azure Blob.

It tests the harness and the design of a scenario. It never tests Event Hubs or Kubernetes, and its result is never evidence.
The contract is the plan for issue 736, revision r4, sections 5.4 to 5.7. docs/operations/rehearsal.md describes it for operators.

K03-producer is different (plan k03-producer-run 3E). Each configuration runs repeat 1 through the scenario's run module
(k03_producer_run.py) and then the phase judge; repeats 2 to 5 are recorded as not attempted. Its subject Job holds two containers,
a NetworkPolicy pauses the broker, and the producer of phase C1 is killed by a scripted signal.

K03-heap-limit (plan k03-heap-cluster-trial 4.8) has no scenario run yet. Its one configuration runs the cluster trial's module
(k03_heap_cluster_trial.py) on the 208 MiB queue limit for one round, without its first trial, and then its `collect`. It uses the
emulation of K03-producer, and the scripted kill reaches only a producer that has no heap limit variable.

K04 is different again (plan k04-dns-smoke 3B.7). It has no scenario run yet, so its one configuration runs the DNS smoke's `run`,
`collect` and `cleanup` (k04_dns_smoke.py). The members run the real worker and librdkafka against the local broker, so their pauses,
idle closes, reconnects and connection rows are real. The `kube-system` commands are emulated, and every DNS query line is synthetic.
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

SUPPORTED = ("C01", "C03", "C10", "C04", "C02", "C07", "C14", "K02", "K03", "K03-producer", "K04", "K03-heap-limit")
DNS_SCENARIO = "K04"
# The synthetic namespace of write_inputs, and the two hosts the emulated CoreDNS log names.
NAMESPACE_NAME = "rehearsal"
EVENTHUBS_HOST = f"{NAMESPACE_NAME}.servicebus.windows.net"
BLOB_HOST = f"{NAMESPACE_NAME}.blob.core.windows.net"
# The emulated CoreDNS log opens as the plan sets it: two other lines may come before the version line CoreDNS prints once it has started.
COREDNS_LOG_HEAD = ("maxprocs: Leaving GOMAXPROCS=2: CPU quota undefined\n"
                    "[WARNING] No files matching import glob pattern: custom/*.server\n"
                    "CoreDNS-1.12.1\n")
COREDNS_POD = {"metadata": {"name": "coredns-rehearsal", "uid": "coredns-rehearsal-uid"},
               "spec": {"containers": [{"name": "coredns", "image": "rehearsal.invalid/coredns:v1.12.1"}]}}
MEMBER_QUERY_LINES = 10
PRODUCER_SCENARIO = "K03-producer"
PRODUCER_TOPIC = "k03-producer"
HEAP_SCENARIO = "K03-heap-limit"
# The scenarios whose subject Job is the two-container producer subject, with a paused broker for the NetworkPolicy.
PRODUCER_SCENARIOS = (PRODUCER_SCENARIO, HEAP_SCENARIO)
HEAP_VARIABLE = "DOTNET_GCHeapHardLimitPercent"
HEAP_QUEUE_MIB = 208  # the one queue limit the K03-heap-limit rehearsal runs
PRODUCER_MEMORY_STAT = "anon 0\nfile 0\n"
PRODUCER_PID_VARIABLE = "PARCHWELL_REHEARSAL_PRODUCER_PID_FILE"
OUTPUT_ROOT_VARIABLE = "PARCHWELL_REHEARSAL_OUTPUT_ROOT"
# The scripted kill of plan 3C.6: a producer rendered below this limit is killed this long after its window starts. Not a memory limit.
KILL_BELOW_MIB = 1024
KILL_AFTER_SECONDS = 20
KILL_POLL_SECONDS = 0.5
# The ending repeat 1 of each configuration must show for the rehearsal to count (plan k03-producer-run 3E).
PRODUCER_ENDINGS = {"C0": "queuefull_before_oom", "C1": "oom_before_queuefull"}
# The judge accepts only a GUID as a workload identity client id, so this synthetic one replaces SYNTHETIC_CLIENT for K03-producer.
SYNTHETIC_GUID = "00000000-0000-0000-0000-000000000000"
# The scenarios whose members read their limits from a cgroup (plan k02-run 3E.2; K03 from plan k03-memory-smoke 3B.6).
CGROUP_SCENARIOS = ("K02", "K03")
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


def repeat_module():
    """consumer_repeat.py loaded for its pause scripts: the emulator recognizes the scripts the live code sends, by equality."""
    if not _REPEAT_MODULE:
        spec = importlib.util.spec_from_file_location("parchwell_consumer_repeat_scripts", Path(__file__).with_name("consumer_repeat.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _REPEAT_MODULE.append(module)
    return _REPEAT_MODULE[0]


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
        self.ip = None  # the synthetic pod address, for K04 only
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
        self.oom_killed = False  # set by the scripted kill of a K03-producer producer host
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


class EmulatedCoreDns:
    """The `kube-system` commands of the K04 DNS smoke (coredns_logging.py): one ConfigMap held in memory, one CoreDNS pod and its log."""

    TAIL = ["-n", "kube-system", "--request-timeout=30s"]
    QUESTIONS = (["get", "configmaps"], ["create", "configmaps"], ["patch", "configmaps"], ["delete", "configmaps"],
                 ["get", "deployments.apps"], ["patch", "deployments.apps"], ["list", "pods"], ["get", "pods", "--subresource=log"])

    def __init__(self):
        self.configmap = None  # kube-system/coredns-custom; it starts absent
        self.log = COREDNS_LOG_HEAD
        self.queries = 0
        self.hosts = 0

    def address(self):
        """The next unique synthetic pod address."""
        self.hosts += 1
        return f"10.244.{self.hosts // 250}.{self.hosts % 250 + 1}"

    def query(self, address, name, count):
        for _ in range(count):
            self.queries += 1
            self.log += (f'[INFO] {address}:{40000 + self.queries} - {self.queries} "A IN {name}. udp 60 false 1232" '
                         "NOERROR qr,rd,ra 106 0.000100000s\n")

    def command(self, args):
        """(exit code, stdout) of one of the forms of plan 3B.4, or None for any other command."""
        if args[:1] != ["kubectl"] or args[-3:] != self.TAIL:
            return None
        words = args[1:-3]
        if words[:2] == ["auth", "can-i"] and words[2:] in self.QUESTIONS:
            return 0, b"yes\n"
        if words[:2] == ["get", "configmap"] and len(words) == 6 and words[3:] == ["--ignore-not-found", "-o", "json"]:
            if words[2] == "coredns-custom" and self.configmap is not None:
                return 0, json.dumps(self.configmap).encode()
            return (0, b"") if words[2] in ("coredns-custom", "container-azm-ms-agentconfig") else None
        if words[:2] == ["create", "-f"] and len(words) == 3:
            self.configmap = json.loads(Path(words[2]).read_text(encoding="utf-8"))
            return 0, b""
        if words[:4] == ["patch", "configmap", "coredns-custom", "--type=merge"] and len(words) == 6 and words[4] == "-p":
            if self.configmap is None:
                return 1, b""
            data = dict(self.configmap.get("data") or {})
            for key, value in json.loads(words[5])["data"].items():
                if value is None:
                    data.pop(key, None)
                else:
                    data[key] = value
            self.configmap = dict(self.configmap, data=data)
            return 0, b""
        if words == ["delete", "configmap", "coredns-custom", "--ignore-not-found"]:
            self.configmap = None
            return 0, b""
        if words in (["rollout", "restart", "deployment/coredns"], ["rollout", "status", "deployment/coredns", "--timeout=180s"]):
            return 0, b""
        if words == ["get", "pods", "-l", "k8s-app=kube-dns", "-o", "json"]:
            return 0, json.dumps({"items": [COREDNS_POD]}).encode()
        if words == ["logs", COREDNS_POD["metadata"]["name"], "-c", "coredns"]:
            return 0, self.log.encode()
        return None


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
        self.pairs = {}  # K03-producer job name -> {container name: HostProcess} of its two containers
        self.policies = {}  # K03-producer NetworkPolicy name -> the applied document; the broker is paused while any exists
        self.broker = None  # set for PRODUCER_SCENARIOS only: runs `docker <verb>` on the broker container and returns the exit code
        self.coredns = None  # set for K04 only: the emulated CoreDNS that answers the kube-system commands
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
        if self.broker is not None:
            handled = self.policy_command(args)
            if handled is not None:
                return handled
        if self.coredns is not None:
            with self.lock:
                handled = self.coredns.command(args)
            if handled is not None:
                return handled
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
        if os.environ.get("PARCHWELL_SCENARIO") in ("K03", *PRODUCER_SCENARIOS):
            for name, text in MEMORY_STATIC_FILES.items():
                (target / name).write_text(text, encoding="utf-8")
        if os.environ.get("PARCHWELL_SCENARIO") in PRODUCER_SCENARIOS:
            (target / "memory.stat").write_text(PRODUCER_MEMORY_STAT, encoding="utf-8")
        return target

    def apply(self, path):
        if self.broker is not None:
            document = self.policy_of(path)
            if document is not None:
                return self.apply_policy(document)
        job = self.job_of(path)
        if job is None:
            return 1
        name = job["metadata"]["name"]
        spec = job["spec"]
        containers = spec["template"]["spec"]["containers"]
        if self.broker is not None and sorted(item["name"] for item in containers) == ["producer", "publisher"]:
            return self.apply_pair(job)
        container = containers[0]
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
            if self.coredns is not None:
                self.log_queries(host, container)
            self.start_host(host, container, name, {}, os.environ.get("PARCHWELL_SCENARIO") in CGROUP_SCENARIOS
                            and container.get("args") == ["--consumer-processing"])
            self.processes[name] = host
        return 0

    def log_queries(self, host, container):
        """K04 (plan k04-dns-smoke 3B.7): give the pod its synthetic address, and add the synthetic queries of a storage check or member host."""
        host.ip = self.coredns.address()
        if container.get("args") == ["--consumer-storage-check"]:
            self.coredns.query(host.ip, BLOB_HOST, 1)
        elif container.get("args") == ["--consumer-processing"]:
            self.coredns.query(host.ip, EVENTHUBS_HOST, MEMBER_QUERY_LINES)

    def start_host(self, host, container, label, extra, cgroup_files):
        """Start the local process of one rendered container, with its log files and its deadline timer. The caller holds the lock."""
        assembly = self.assembly(host.worker)
        environment = {key: os.environ[key] for key in self.inherited if key in os.environ}
        fields = {"metadata.name": host.pod, "metadata.uid": host.uid, "spec.nodeName": host.node}
        for item in container.get("env") or []:
            if "value" in item:
                value = str(item["value"])
                environment[item["name"]] = str(assembly.parent) if value == "/app" else self.remap(value, host.job)
            else:
                environment[item["name"]] = fields[item["valueFrom"]["fieldRef"]["fieldPath"]]
        environment.update(
            PARCHWELL_REHEARSAL_HOST="1", PARCHWELL_REHEARSAL_BOOTSTRAP=self.bootstrap, PARCHWELL_REHEARSAL_CA=str(self.certificate_path),
            PARCHWELL_REHEARSAL_STORE=str(self.store), PARCHWELL_REHEARSAL_ARGS=json.dumps(container.get("args") or []), **extra)
        logs = self.directory / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        sequence = len(list(logs.glob(f"{label}.*.stdout")))
        if cgroup_files:
            cgroup = self.write_cgroup(f"{label}.{sequence}", container)
            if cgroup is not None:
                environment[CGROUP_VARIABLE] = str(cgroup)
        host.stdout = logs / f"{label}.{sequence}.stdout"
        host.stderr = logs / f"{label}.{sequence}.stderr"
        argv = self.host_command(host.worker, assembly)
        with host.stdout.open("wb") as out, host.stderr.open("wb") as err:
            # A new session gives the process its own group, so the deadline and `kubectl delete job` end it with everything it started.
            host.process = subprocess.Popen(argv, cwd=self.repo, env=environment, stdout=out, stderr=err, start_new_session=True)
        host.timer = threading.Timer(host.deadline, self.deadline_kill, args=(host,))
        host.timer.daemon = True
        host.timer.start()
        self.started.append(host)

    def apply_pair(self, job):
        """The two-container Job of K03-producer (plan 3C.6): one host per container, `producer` first, in one shared output directory."""
        name, spec = job["metadata"]["name"], job["spec"]
        containers = {item["name"]: item for item in spec["template"]["spec"]["containers"]}
        found = {role: IMAGE_REFERENCE.match(item["image"]) for role, item in containers.items()}
        if any(match is None for match in found.values()):
            return 1
        with self.lock:
            if self.closed or name in self.pairs:
                return 1
            pod = name + "-" + "".join(secrets.choice(POD_SUFFIX_CHARACTERS) for _ in range(5))
            uid = str(uuid.uuid4())
            work = self.directory / "work" / name
            output = work / "producer-subject"
            output.mkdir(parents=True, exist_ok=True)
            pid_file = work / "producer.pid"
            pair = self.pairs[name] = {}
            for role in ("producer", "publisher"):
                host = HostProcess(name, found[role].group(1), pod, uid, "rehearsal-node", role, int(spec["activeDeadlineSeconds"]))
                extra = {OUTPUT_ROOT_VARIABLE: str(output)}
                if role == "publisher":
                    extra[PRODUCER_PID_VARIABLE] = str(pid_file)
                self.start_host(host, containers[role], f"{name}.{role}", extra, True)
                pair[role] = host
                if role == "producer":
                    pid_file.write_text(f"{host.process.pid}\n", encoding="utf-8")
            memory = self.memory_bytes(((containers["producer"].get("resources") or {}).get("limits") or {}).get("memory"))
            # The scripted kill stands for a kill by the kernel. It spares a producer with a lowered heap limit, which only
            # K03-heap-limit renders.
            lowered = any(item["name"] == HEAP_VARIABLE for item in containers["producer"].get("env") or [])
            if not lowered and memory is not None and memory < KILL_BELOW_MIB * MEMORY_UNITS["Mi"]:
                threading.Thread(target=self.kill_after_window, args=(pair["producer"], output / "journal.jsonl"), daemon=True).start()
        return 0

    def kill_after_window(self, host, journal):
        """The scripted kill: SIGKILL to the producer host KILL_AFTER_SECONDS after its journal holds `window_start`."""
        seen = None
        while host.running():
            if seen is None and journal.is_file() and b'"kind":"window_start"' in journal.read_bytes():
                seen = time.monotonic()
            if seen is not None and time.monotonic() - seen >= KILL_AFTER_SECONDS:
                host.oom_killed = True
                self.kill(host)
                return
            time.sleep(KILL_POLL_SECONDS)

    # -- the NetworkPolicy of K03-producer, emulated as a paused broker ----------------------------------------------

    @staticmethod
    def policy_of(path):
        """The NetworkPolicy in an applied file, or None."""
        documents = [document for document in yaml.safe_load_all(path.read_text(encoding="utf-8")) if isinstance(document, dict)]
        found = [document for document in documents if document.get("kind") == "NetworkPolicy"]
        return found[0] if len(found) == 1 and len(documents) == 1 else None

    def apply_policy(self, document):
        with self.lock:
            if self.closed or not self.policies and self.broker("pause"):
                return 1
            self.policies[document["metadata"]["name"]] = document
        return 0

    def policy_command(self, args):
        """`kubectl auth can-i`, and the get and delete of one NetworkPolicy by name; None for any other command."""
        if args[:3] == ["kubectl", "auth", "can-i"] and len(args) == 8 and args[4:] == [
                "networkpolicies.networking.k8s.io", "-n", "parchwell", "--request-timeout=30s"]:
            return 0, b"yes\n"
        if args[:3] == ["kubectl", "get", "networkpolicy"] and args[4:] in (
                ["-n", "parchwell", "-o", "json", "--request-timeout=30s"],
                ["-n", "parchwell", "--ignore-not-found", "-o", "json", "--request-timeout=30s"]):
            with self.lock:
                document = self.policies.get(args[3])
            if document is not None:
                return 0, json.dumps(document).encode()
            return (0 if "--ignore-not-found" in args else 1), b""
        if args[:3] == ["kubectl", "delete", "networkpolicy"] and args[4:] == [
                "-n", "parchwell", "--ignore-not-found", "--wait=true", "--timeout=60s", "--request-timeout=30s"]:
            with self.lock:
                if args[3] in self.policies:
                    if len(self.policies) == 1 and self.broker("unpause"):
                        return 1, b""
                    del self.policies[args[3]]
            return 0, b""
        return None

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
        hosts = self.hosts_of(job)
        if not hosts:
            return 124
        end = time.monotonic() + seconds
        try:
            for host in hosts:
                host.process.wait(timeout=max(0, end - time.monotonic()))
                host.finish()
        except subprocess.TimeoutExpired:
            return 124
        return 0 if all(host.process.returncode == 0 and not host.ended_by_deadline for host in hosts) else 1

    def hosts_of(self, job):
        """The host processes of a Job: one, or the two of a K03-producer Job; empty when there is no such Job."""
        with self.lock:
            if job in self.pairs:
                return list(self.pairs[job].values())
            host = self.processes.get(job)
        return [] if host is None else [host]

    def collect_job(self, job, label):
        hosts = self.hosts_of(job)
        if not hosts:
            return 1
        destination = self.artifacts / (label or job)
        destination.mkdir(parents=True, exist_ok=True)
        for host in hosts:
            for kind, source in (("stdout", host.stdout), ("stderr", host.stderr)):
                shutil.copyfile(source, destination / f"{host.pod}.containers.{host.container}.{kind}.log")
        if job in self.pairs:  # the producer smoke reads each container's ending from this file, as from the live collection
            (destination / "pods.json").write_bytes(self.pods(job))
        return 0

    def delete_job(self, job):
        with self.lock:
            host = self.processes.pop(job, None)
            hosts = list(self.pairs.pop(job, {}).values()) + ([] if host is None else [host])
        for item in hosts:
            self.kill(item)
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
        status = {"phase": phase, "containerStatuses": [{"name": host.container, "state": state}]}
        if host.ip is not None:
            status["podIP"] = host.ip
        return {"metadata": metadata, "spec": {"nodeName": host.node}, "status": status}

    def pair_object(self, pair):
        """The pod object of a two-container Job: Running while either host runs, Succeeded only when both ended with exit 0."""
        codes = {role: host.finish() for role, host in pair.items()}
        statuses = []
        for role, host in pair.items():
            status = self.pod_object(host, codes[role])["status"]["containerStatuses"][0]
            if host.oom_killed and "terminated" in status["state"]:
                status["state"]["terminated"]["reason"] = "OOMKilled"
            statuses.append(status)
        phase = ("Running" if any(code is None for code in codes.values())
                 else "Succeeded" if all(code == 0 for code in codes.values()) else "Failed")
        host = pair["producer"]
        return {"metadata": {"name": host.pod, "uid": host.uid}, "spec": {"nodeName": host.node},
                "status": {"phase": phase, "containerStatuses": statuses}}

    def pods(self, job):
        with self.lock:
            pair = dict(self.pairs.get(job, {}))
            host = self.processes.get(job)
        if pair:
            return json.dumps({"items": [self.pair_object(pair)]}).encode()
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
            hosts = list(self.processes.values()) + [host for pair in self.pairs.values() for host in pair.values()]
            self.processes.clear()
            self.pairs.clear()
            if self.policies and self.broker is not None:
                self.broker("unpause")
                self.policies.clear()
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
        """The scenario's phases in the order of SCENARIOS in phase.py. K04 rehearses its DNS smoke once, in C0, until pull request 4
        of plan k04-run rehearses the scenario (3B.7)."""
        return ["C0"] if selected == DNS_SCENARIO else list(self.scenarios[selected])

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
        if selected in PRODUCER_SCENARIOS:
            emulator.broker = lambda verb: self.docker([verb, container]).returncode
        if selected == DNS_SCENARIO:
            emulator.coredns = EmulatedCoreDns()
        self.emulators.append(emulator)
        try:
            if not self.start_broker(directory, container, run_id, port, certificate) or (
                    selected in PRODUCER_SCENARIOS and not self.create_topic(container, PRODUCER_TOPIC)):
                self.failure = "rehearsal_broker_not_ready"
                return self.entry(phase_name, "not_run")
            if selected == PRODUCER_SCENARIO:
                return self.rehearse_producer(selected, phase_name, directory, run_id, emulator)
            if selected == HEAP_SCENARIO:
                return self.rehearse_heap_limit(selected, phase_name, directory, run_id, emulator)
            if selected == DNS_SCENARIO:
                return self.rehearse_dns_smoke(selected, phase_name, directory, run_id, emulator)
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
        return self.create_topic(container, TOPIC_NAME)

    def create_topic(self, container, topic):
        created = self.docker(["exec", container, "kafka-topics", "--bootstrap-server", "localhost:9095", "--create", "--topic", topic,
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
        namespace = NAMESPACE_NAME
        client = SYNTHETIC_GUID if selected in PRODUCER_SCENARIOS else SYNTHETIC_CLIENT
        accounts = {role: {"name": role, "client_id": client, "subject": f"system:serviceaccount:parchwell:{role}"}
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

    def prepare_phase(self, selected, phase_name, directory, run_id, emulator):
        """The phase inputs, the environment and a Phase whose every external command goes to the emulator."""
        self.write_inputs(selected, phase_name, directory, run_id)
        (directory / "private").chmod(0o700)
        (directory / "artifacts").chmod(0o700)
        os.environ.update(PARCHWELL_SCENARIO=selected, PARCHWELL_PRIVATE_DIRECTORY=str(directory / "private"),
                          PARCHWELL_ARTIFACT_DIRECTORY=str(directory / "artifacts"), PARCHWELL_REPOSITORY=str(self.repo))
        phase = self.phase_class()
        phase.run = emulator.run  # every external command goes to the emulator; a repeat also replaces the two watch and log starts
        return phase

    def rehearse_producer(self, selected, phase_name, directory, run_id, emulator):
        """Run repeat 1 and the phase judge (plan k03-producer-run 3E). Counted from the candidate's first repeat.

        The judge's exit code is not used: repeats 2 to 5 are not attempted, so the phase is never complete and the judge
        always exits 1. There is no role assignment in the emulator, so there is no grant to wait for.
        """
        phase = self.prepare_phase(selected, phase_name, directory, run_id, emulator)
        module = phase.k03_producer_run()
        try:
            module.Run(phase, self.phase_class.read.__globals__["Failure"]).run(repeats=(1,), grant_wait_seconds=0)
            phase.run_mode("judge", None)
        except Aborted:
            pass  # the emulator met an argv it does not handle; the failure is recorded below
        if emulator.unsupported:
            self.failure = "rehearsal_command_unsupported"
        candidate = directory / "store" / "verifier" / run_id / phase_name.upper() / "candidate.json"
        if not candidate.is_file():
            return self.entry(phase_name, "not_counted", reasons=["candidate_missing"])
        first = json.loads(candidate.read_text(encoding="utf-8"))["repeats"][0]
        reasons = list(first.get("reasons") or [])
        if first.get("status") != "complete_valid" and not reasons:
            reasons.append(f"repeat_status_{first.get('status')}")
        if first.get("ending") != PRODUCER_ENDINGS[phase_name.upper()]:
            reasons.append(f"ending_{first.get('ending')}")
        return self.entry(phase_name, "not_counted" if reasons else "counted", reasons=reasons or None)

    def rehearse_heap_limit(self, selected, phase_name, directory, run_id, emulator):
        """Run the heap-limit trial module on one queue limit and its `collect` (plan k03-heap-cluster-trial 4.8).

        Counted when `collect` exits 0, the default trial is killed with a full queue, the lowered trial survived, and neither has
        a reason other than `heap_limit_mismatch`. That one is expected: the local process has no memory limit for the runtime to
        take a percent of. The exit code of `run` is not used, because one pair never settles the outcome.
        """
        phase = self.prepare_phase(selected, phase_name, directory, run_id, emulator)
        spec = importlib.util.spec_from_file_location("parchwell_k03_heap_cluster_rehearsal",
                                                      Path(__file__).with_name("k03_heap_cluster_trial.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        trial_run = module.Smoke(phase, self.phase_class.read.__globals__["Failure"])
        reasons = []
        try:
            trial_run.run(queue_limits=(HEAP_QUEUE_MIB,), rounds=1, oom_trial=False, grant_wait_seconds=0)
            if trial_run.collect() != 0:
                reasons.append("collect_failed")
            else:
                artifacts = directory / "artifacts" / module.ARTIFACT
                evidence = json.loads((artifacts / f"{module.ARTIFACT}.json").read_text(encoding="utf-8"))
                trials = {trial["case"]: trial for trial in evidence["trials"]}
                default_name = module.case_name(HEAP_QUEUE_MIB, None)
                lowered_name = module.case_name(HEAP_QUEUE_MIB, module.LOWERED[HEAP_QUEUE_MIB])
                default, lowered = trials.get(default_name), trials.get(lowered_name)
                for name, trial in ((default_name, default), (lowered_name, lowered)):
                    if trial is None:
                        reasons.append(f"trial_missing_{name}")
                        continue
                    print(f"rehearsal {HEAP_SCENARIO} case={name} end_state={trial['end_state']} queue_full={trial['queue_full']} "
                          f"reasons={','.join(trial['reasons'])}", flush=True)
                    reasons += [f"{reason}_{name}" for reason in trial["reasons"] if reason != "heap_limit_mismatch"]
                if default and not (default["end_state"] == "killed" and default["queue_full"]):
                    reasons.append(f"not_killed_with_a_full_queue_{default_name}")
                if lowered and not lowered["survived"]:
                    reasons.append(f"did_not_survive_{lowered_name}")
        except Aborted:
            reasons.append("aborted")  # the emulator met an argv it does not handle; the failure is recorded below
        if emulator.unsupported:
            self.failure = "rehearsal_command_unsupported"
        return self.entry(phase_name, "not_counted" if reasons else "counted", reasons=reasons or None)

    def rehearse_dns_smoke(self, selected, phase_name, directory, run_id, emulator):
        """Run the K04 DNS smoke's `run`, `collect` and `cleanup` against the emulator (plan k04-dns-smoke 3B.7).

        Counted when `run` and `collect` exit 0, trials 2 and 3 each show at least one subject reconnect, and `cleanup` then exits 0 with
        the ConfigMap absent. The DNS counts are synthetic and are never evidence; the reconnects are librdkafka's, against the local broker.
        """
        phase = self.prepare_phase(selected, phase_name, directory, run_id, emulator)
        spec = importlib.util.spec_from_file_location("parchwell_k04_dns_rehearsal", Path(__file__).with_name("k04_dns_smoke.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        smoke = module.Smoke(phase, self.phase_class.read.__globals__["Failure"])
        reasons = []
        try:
            if smoke.run() != 0:
                reasons.append("run_failed")
            if smoke.collect() != 0:
                reasons.append("collect_failed")
            else:
                evidence = json.loads((directory / "artifacts" / "k04-dns-smoke" / "k04-dns-smoke.json").read_text(encoding="utf-8"))
                for trial in evidence["trials"]:
                    subject = (trial["members"] or {}).get("subject") or {}
                    handles = (subject.get("connections") or {}).get("handles") or []
                    found = sum(handle["reconnects"] or 0 for handle in handles)
                    print(f"rehearsal K04 trial={trial['trial']} outcome={trial['outcome']} dns_outcome={trial['dns_outcome']} "
                          f"subject_reconnects={found}", flush=True)
                    if trial["trial"] in (2, 3) and found < 1:
                        reasons.append(f"no_reconnect_trial_{trial['trial']}")
            if smoke.cleanup() != 0 or emulator.coredns.configmap is not None:
                reasons.append("cleanup_failed")
        except Aborted:
            reasons.append("aborted")  # the emulator met an argv it does not handle; the failure is recorded below
        if emulator.unsupported:
            self.failure = "rehearsal_command_unsupported"
        return self.entry(phase_name, "not_counted" if reasons else "counted", reasons=reasons or None)

    def repeat(self, selected, phase_name, directory, run_id, emulator):
        phase = self.prepare_phase(selected, phase_name, directory, run_id, emulator)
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
