"""CoreDNS query logging for K04: turn it on, read it, count one member's queries, and turn it off again. The K04 scenario run and its
rehearsal use it (plan k04-run, issue 1023, sections 3B.3, 3B.4 and 3D.1).

The contract is plan k04-dns-smoke (issue 1023), section 3B.4. Logging is one key, `parchwell-k04.override`, in the ConfigMap
`kube-system/coredns-custom`, followed by a restart of the `coredns` Deployment. While it is on, CoreDNS logs the queries of every pod
in the cluster, so this module never prints a log line, a DNS name or a client address, and writes raw logs only to the private directory.
`disable` reads no phase file, so both workflow jobs can run it.
"""
import ipaddress
import json
import re

NAMESPACE = "kube-system"
CONFIGMAP = "coredns-custom"
KEY = "parchwell-k04.override"
KEY_VALUE = "log\n"
LABEL, LABEL_VALUE = "parchwell.io/created-by", "k04"
# When this ConfigMap exists, the default that keeps kube-system logs out of Log Analytics may not hold (plan section 7, D3).
AGENT_CONFIGMAP = "container-azm-ms-agentconfig"
DEPLOYMENT = "deployment/coredns"
SELECTOR = "k8s-app=kube-dns"
CONTAINER = "coredns"
# The eight `kubectl auth can-i` questions of plan 3B.4 step 1, by the key under which the answer is recorded.
PERMISSIONS = (("get_configmaps", ("get", "configmaps")), ("create_configmaps", ("create", "configmaps")),
               ("patch_configmaps", ("patch", "configmaps")), ("delete_configmaps", ("delete", "configmaps")),
               ("get_deployments", ("get", "deployments.apps")), ("patch_deployments", ("patch", "deployments.apps")),
               ("list_pods", ("list", "pods")), ("get_pod_logs", ("get", "pods", "--subresource=log")))
# Caps of plan 3B.3 and 3B.4, not measurements.
ENABLE_CAP_SECONDS = 600
ROLLOUT_TIMEOUT_SECONDS = 180
POD_WAIT_CAP_SECONDS = 120
POLL_INTERVAL_SECONDS = 5
CONFIRM_CAP_SECONDS = 60
START_READ_CAP_SECONDS = 120
MIB = 1024 * 1024
LOG_MAXIMUM = 64 * MIB
# Phase.run refuses a command this close to its deadline (phase.py TERMINATION_RESERVE), so a poll stops there instead of spinning.
DEADLINE_RESERVE_SECONDS = 5
# Why enabling stopped. `coredns_command_failed` covers a kubectl read or write for which plan 3B.4 names no reason of its own.
ENABLE_REASONS = ("coredns_not_permitted", "log_agent_configured", "coredns_custom_in_use", "coredns_restart_failed",
                  "coredns_command_failed", "query_logging_not_confirmed")
CUSTOM_STATES = ("absent", "empty", "ours", "in_use")
# Causes that keep a trial's log reads from being counted, in the order of precedence of plan 3B.4 "Logs".
LOG_CAUSES = ("coredns_pods_changed", "coredns_log_truncated", "coredns_log_unreadable")
CLASSES = ("absolute", "search", "other")
VERSION_PREFIX = b"CoreDNS-"
# The CoreDNS v1.12.1 default log format (plugin/log/README.md "Log Format"), with or without the `[INFO] ` that log.Infof adds:
# {remote}:{port} - {>id} "{type} {class} {name} {proto} {size} {>do} {>bufsize}" {rcode} {>rflags} {rsize} {duration}
# CoreDNS prints `-` for {rcode} and {>rflags} when it holds no response, as when its upstream times out (plugin/pkg/replacer/replacer.go).
QUERY = re.compile(r'(?:\[INFO\] )?(?P<remote>\[[^\]]+\]|[0-9.]+):[0-9]+ - [0-9]+ "(?P<type>[A-Za-z0-9-]+) [A-Za-z0-9-]+ (?P<name>\S+) '
                   r'(?:udp|tcp) [0-9]+ (?:true|false) [0-9]+" (?P<rcode>[A-Z0-9]+|-) \S* ?[0-9]+ [0-9.]+[a-zµ]*s')
IMAGE_TAG = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")


def complete_lines(content):
    """The part of a log up to and including its last newline."""
    return content[:content.rfind(b"\n") + 1]


def has_query_line(content):
    return any(QUERY.match(line.decode("utf-8", "replace")) for line in content.split(b"\n"))


def count_queries(lines, address, host):
    """One member's queries among `lines` (bytes), matched by its pod IP address; no log time is compared with a member's time.

    A query's class is `absolute` when its name is `host` with a trailing dot, `search` when it starts with `host` and a dot and is longer,
    and `other` otherwise. A line that holds the address but does not have the log format counts in `unparsed`. The result holds counts,
    query types, response codes and classes only, and no name or address.
    """
    absolute = host.lower() + "."
    mentions = re.compile(r"(?<![0-9.])" + re.escape(address) + r"(?![0-9.])")
    rows, search_names, unparsed = {}, set(), 0
    for line in lines:
        text = line.decode("utf-8", "replace").rstrip("\r")
        found = QUERY.match(text)
        if found is None:
            unparsed += bool(mentions.search(text))
            continue
        if found["remote"] != address:
            continue
        name = found["name"].lower()
        if name == absolute:
            kind = "absolute"
        elif name.startswith(absolute):
            kind = "search"
            search_names.add(name)
        else:
            kind = "other"
        key = (kind, found["type"].upper(), found["rcode"])
        rows[key] = rows.get(key, 0) + 1
    return {"event_hubs": sum(number for (kind, _, _), number in rows.items() if kind != "other"),
            "other": sum(number for (kind, _, _), number in rows.items() if kind == "other"),
            "unparsed": unparsed, "distinct_search_names": len(search_names),
            "rows": [{"class": kind, "type": query_type, "rcode": rcode, "count": rows[kind, query_type, rcode]}
                     for kind, query_type, rcode in sorted(rows)]}


def pod_address(value):
    """The pod's IPv4 or IPv6 address in the form CoreDNS logs it, or None."""
    try:
        address = ipaddress.ip_address(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return None if address is None else f"[{address}]" if address.version == 6 else str(address)


def dns_outcome(causes, start, end, addresses):
    """Why a trial's or repeat's queries are not counted, or "counted": the log causes first, in the order of plan 3B.4, then the pod addresses.

    `start` and `end` map a CoreDNS pod UID to its log at each read. The end read must begin with the start read's complete lines, byte for
    byte. `addresses` maps `subject`, `witness` and every further pod (the load generator, and in the scenario run the start line) to its
    address. A member may share its address with no other of these pods.
    """
    causes = set(causes)
    if any(not end[uid].startswith(complete_lines(content)) for uid, content in start.items() if uid in end):
        causes.add("coredns_log_truncated")
    for cause in LOG_CAUSES:
        if cause in causes:
            return cause
    if any(value is None for value in [*(addresses.get(role) for role in ("subject", "witness", "loadgen")), *addresses.values()]):
        return "pod_ip_missing"
    subject, witness = addresses["subject"], addresses["witness"]
    others = [value for role, value in addresses.items() if role not in ("subject", "witness")]
    return "pod_ip_shared" if subject == witness or subject in others or witness in others else "counted"


def image_tag(pod):
    """The tag of the pod's `coredns` image, or None. The registry and repository are never kept."""
    for container in (pod.get("spec") or {}).get("containers") or []:
        if isinstance(container, dict) and container.get("name") == CONTAINER and isinstance(container.get("image"), str):
            last = container["image"].split("@", 1)[0].rsplit("/", 1)[-1]
            tag = last.partition(":")[2]
            return tag if IMAGE_TAG.fullmatch(tag) else None
    return None


class CoreDNS:
    """The commands of plan 3B.4, issued through `Phase.run` (`p`). Every kubectl command names kube-system and a request timeout."""

    def __init__(self, p, strict_json, monotonic, sleep):
        self.p, self.strict_json, self.monotonic, self.sleep = p, strict_json, monotonic, sleep

    def kubectl(self, args, seconds=30, output=None, maximum=4 * MIB):
        return self.p.run(["kubectl", *args, "-n", NAMESPACE, "--request-timeout=30s"], seconds, output=output, maximum=maximum)

    def capped(self, seconds, function, *args):
        """Run `function` with the command deadline set to `seconds` from now, or to the earlier deadline already set."""
        previous = self.p.command_deadline
        deadline = self.monotonic() + seconds
        self.p.command_deadline = deadline if previous is None else min(previous, deadline)
        try:
            return function(*args)
        finally:
            self.p.command_deadline = previous

    def read_configmap(self, name):
        """(True, the object), (True, None) when it does not exist, or (False, None) when the read failed."""
        target = self.p.private / f"configmap-{name}.json"
        if self.kubectl(["get", "configmap", name, "--ignore-not-found", "-o", "json"], output=target):
            return False, None
        try:
            content = target.read_bytes()
            if not content.strip():
                return True, None
            found = self.strict_json(content)
        except Exception:  # an unreadable answer is a failed read
            return False, None
        return (True, found) if isinstance(found, dict) else (False, None)

    @staticmethod
    def keys(configmap):
        return set(configmap.get("data") or {}) | set(configmap.get("binaryData") or {})

    def list_pods(self):
        """[{name, uid, tag, deleting}] of the CoreDNS pods, or None when the list failed or is malformed."""
        target = self.p.private / "coredns-pods.json"
        if self.kubectl(["get", "pods", "-l", SELECTOR, "-o", "json"], output=target):
            return None
        try:
            pods = []
            for item in self.strict_json(target.read_bytes())["items"]:
                metadata = item["metadata"]
                if not isinstance(metadata["name"], str) or not isinstance(metadata["uid"], str):
                    return None
                pods.append({"name": metadata["name"], "uid": metadata["uid"], "tag": image_tag(item),
                             "deleting": metadata.get("deletionTimestamp") is not None})
            return pods
        except Exception:
            return None

    # -- on -------------------------------------------------------------------------------------------------------------

    def enable(self):
        """Steps 1 to 6 of plan 3B.4, within 600 s. Returns (reason or None, record, [(pod name, pod UID)])."""
        record = {"permissions": dict.fromkeys(name for name, _ in PERMISSIONS), "agent_config_present": None, "custom_state": None,
                  "restart_completed": False, "confirmed": False, "pod_count": None, "image_tags": [], "log_bytes": None}
        pods = []
        return self.capped(ENABLE_CAP_SECONDS, self.enable_steps, record, pods), record, pods

    def enable_steps(self, record, pods):
        for name, question in PERMISSIONS:
            target = self.p.private / f"can-i-{name}.txt"
            self.kubectl(["auth", "can-i", *question], output=target)  # "no" exits 1, so the answer is read from the output
            # A refusal can carry a reason after the word ("no - ..."), so only the first word is the answer.
            words = target.read_text(errors="replace").split() if target.is_file() else []
            record["permissions"][name] = words[0] if words and words[0] in ("yes", "no") else None
        if any(answer != "yes" for answer in record["permissions"].values()):
            return "coredns_not_permitted"
        read, agent = self.read_configmap(AGENT_CONFIGMAP)
        if not read:
            return "coredns_command_failed"
        record["agent_config_present"] = agent is not None
        if agent is not None:
            return "log_agent_configured"
        read, custom = self.read_configmap(CONFIGMAP)
        if not read:
            return "coredns_command_failed"
        keys = set() if custom is None else self.keys(custom)
        record["custom_state"] = "absent" if custom is None else "empty" if not keys else "ours" if keys == {KEY} else "in_use"
        if record["custom_state"] == "in_use":
            return "coredns_custom_in_use"
        if self.write_key(custom is None):
            return "coredns_command_failed"
        record["restart_completed"] = self.restart()
        if not record["restart_completed"]:
            return "coredns_restart_failed"
        found = self.settled_pods()
        if not found:
            return "coredns_restart_failed"
        pods.extend((pod["name"], pod["uid"]) for pod in found)
        record["pod_count"] = len(found)
        record["image_tags"] = sorted({pod["tag"] for pod in found if pod["tag"] is not None})
        return None

    def write_key(self, create):
        if create:
            manifest = self.p.private / "coredns-custom.json"
            manifest.write_text(json.dumps({"apiVersion": "v1", "kind": "ConfigMap",
                                            "metadata": {"name": CONFIGMAP, "labels": {LABEL: LABEL_VALUE}},
                                            "data": {KEY: KEY_VALUE}}) + "\n", encoding="utf-8")
            return self.kubectl(["create", "-f", str(manifest)])
        return self.patch_key(KEY_VALUE)

    def patch_key(self, value):
        return self.kubectl(["patch", "configmap", CONFIGMAP, "--type=merge", "-p", json.dumps({"data": {KEY: value}})])

    def restart(self):
        """Restart coredns and wait for the rollout; True only when both commands succeeded."""
        if self.kubectl(["rollout", "restart", DEPLOYMENT]):
            return False
        return not self.kubectl(["rollout", "status", DEPLOYMENT, f"--timeout={ROLLOUT_TIMEOUT_SECONDS}s"], ROLLOUT_TIMEOUT_SECONDS + 30)

    def deadline_near(self):
        deadline = self.p.command_deadline
        return deadline is not None and deadline - self.monotonic() <= DEADLINE_RESERVE_SECONDS

    def settled_pods(self):
        """The pods once none carries a deletionTimestamp, polled for at most 120 s; None at the cap. A rollout can report success early."""
        started = self.monotonic()
        while True:
            pods = self.list_pods()
            if pods is not None and not any(pod["deleting"] for pod in pods):
                return pods
            if self.monotonic() - started >= POD_WAIT_CAP_SECONDS or self.deadline_near():
                return None
            self.sleep(POLL_INTERVAL_SECONDS)

    def confirm(self, pods):
        """Poll every 5 s, for at most 60 s, until some recorded pod's log holds a query line."""
        def poll():
            started = self.monotonic()
            while True:
                for name, _ in pods:
                    content = self.log(name)
                    if content is not None and has_query_line(content):
                        return True
                if self.monotonic() - started >= CONFIRM_CAP_SECONDS or self.deadline_near():
                    return False
                self.sleep(POLL_INTERVAL_SECONDS)
        return self.capped(CONFIRM_CAP_SECONDS, poll)

    # -- reads ----------------------------------------------------------------------------------------------------------

    def log(self, pod):
        """One pod's `coredns` log, at most 64 MiB, or None when the read failed or was cut."""
        target = self.p.private / "coredns.log"
        try:
            if self.kubectl(["logs", pod, "-c", CONTAINER], 60, output=target, maximum=LOG_MAXIMUM):
                return None
            return target.read_bytes()
        except OSError:
            return None
        finally:
            target.unlink(missing_ok=True)

    def read(self, pods):
        """One read of every recorded pod's log, after listing the pods. Returns (set of LOG_CAUSES that hold, {pod UID: log})."""
        causes, logs = set(), {}
        listed = self.list_pods()
        if listed is None:
            causes.add("coredns_log_unreadable")
        elif {pod["uid"] for pod in listed} != {uid for _, uid in pods} or any(pod["deleting"] for pod in listed):
            causes.add("coredns_pods_changed")
        for name, uid in pods:
            content = self.log(name)
            if content is None:
                causes.add("coredns_log_unreadable")
                continue
            logs[uid] = content
            if not any(line.startswith(VERSION_PREFIX) for line in content.split(b"\n")):
                causes.add("coredns_log_truncated")
        return causes, logs

    # -- off ------------------------------------------------------------------------------------------------------------

    def disable(self):
        """Remove our ConfigMap or our key, restart coredns, and return 0 only when the key is gone and the rollout completed."""
        read, custom = self.read_configmap(CONFIGMAP)
        if read and custom is not None:
            if ((custom.get("metadata") or {}).get("labels") or {}).get(LABEL) == LABEL_VALUE:
                self.kubectl(["delete", "configmap", CONFIGMAP, "--ignore-not-found"])
            elif KEY in self.keys(custom):
                self.patch_key(None)
        restarted = self.restart()  # even when the key was already gone: an earlier cleanup may have stopped between the two steps
        read, custom = self.read_configmap(CONFIGMAP)
        absent = read and (custom is None or KEY not in self.keys(custom))
        print(f"coredns query logging: key_absent={str(bool(absent)).lower()} restart_completed={str(restarted).lower()}", flush=True)
        return 0 if absent and restarted else 1
