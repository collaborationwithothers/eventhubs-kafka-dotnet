"""Background kubectl watch and log stream of one pod, shared by the C18 stop smoke and the C18 repeats.

The code moved here unchanged from c18_stop_smoke.py, with the names it uses from outside the moved ranges:
CONTAINER, WATCH_BYTE_LIMIT and utc(). The workflow alone creates and deletes every Job and pod (ADR-020).
"""
import codecs
import json
import os
import signal
import subprocess
import threading
from datetime import datetime, timezone

CONTAINER = "enrichment-consumer"
MIB = 1024 * 1024
WATCH_BYTE_LIMIT = 8 * MIB


def utc():
    return datetime.now(timezone.utc)


def terminated_state(pod):
    """The state.terminated object of the enrichment-consumer container, with snake-case keys, or None."""
    try:
        for status in pod["status"]["containerStatuses"]:
            if status.get("name") == CONTAINER and isinstance(status.get("state", {}).get("terminated"), dict):
                found = status["state"]["terminated"]
                return {"exit_code": found.get("exitCode"), "signal": found.get("signal"), "reason": found.get("reason"),
                        "started_at": found.get("startedAt"), "finished_at": found.get("finishedAt")}
    except (KeyError, TypeError, AttributeError):
        return None
    return None


def stop_group(process):
    """Stop the process group of a background kubectl: TERM, then KILL after 5 s."""
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=5)
        except (ProcessLookupError, PermissionError):
            pass
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


class Watch:
    """One `kubectl get pod --watch --output-watch-events -o json` in the background.

    It parses the stream as a sequence of JSON objects, each with keys type and object, and stamps each with the runner
    time at which it was complete. Output that does not parse sets malformed and stops the parsing; the trial goes on.
    """
    def __init__(self, args, cwd):
        self.events = []
        self.started = False
        self.malformed = False
        self.text = ""
        self.seen = 0
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="strict")
        self.process = None
        self.thread = None
        self.stopped = False
        try:
            self.process = subprocess.Popen(args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                            stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            return
        self.started = True
        self.thread = threading.Thread(target=self.read, daemon=True)
        self.thread.start()

    def read(self):
        descriptor = self.process.stdout.fileno()
        while True:
            try:
                chunk = os.read(descriptor, 65536)
            except OSError:
                break
            if not chunk:
                break
            self.feed(chunk)
        self.finish()

    def feed(self, chunk):
        if self.malformed:
            return
        self.seen += len(chunk)
        try:
            self.text += self.decoder.decode(chunk)
        except UnicodeDecodeError:
            self.malformed = True
            return
        if self.seen > WATCH_BYTE_LIMIT:
            self.malformed = True
            return
        decoder = json.JSONDecoder()
        while True:
            self.text = self.text.lstrip()
            if not self.text:
                return
            if self.text[0] != "{":
                self.malformed = True
                return
            try:
                event, end = decoder.raw_decode(self.text)
            except json.JSONDecodeError:
                return  # incomplete so far; finish() decides at the end of the stream
            if not isinstance(event, dict) or "type" not in event or not isinstance(event.get("object"), dict):
                self.malformed = True
                return
            self.events.append({"type": event["type"], "object": event["object"], "received_at": utc()})
            self.text = self.text[end:]

    def finish(self):
        if self.text.strip():
            self.malformed = True

    def stop(self):
        if self.process is not None and not self.stopped:
            self.stopped = True
            if self.process.poll() not in (None, 0) and not self.events:
                self.started = False  # the command exited non-zero before it printed an event, for example a Forbidden watch
            stop_group(self.process)
        if self.thread is not None:
            self.thread.join(timeout=5)
            if not self.thread.is_alive():
                self.process.stdout.close()


class LogStream:
    """One `kubectl logs -f` in the background, written to a private file."""
    def __init__(self, args, path, cwd):
        self.path = path
        self.started = False
        self.process = None
        self.stopped = False
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                self.process = subprocess.Popen(args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=stream,
                                                stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            return
        self.started = True

    def stop(self):
        if self.process is not None and not self.stopped:
            self.stopped = True
            if self.process.poll() not in (None, 0) and self.path.stat().st_size == 0:
                self.started = False  # the command exited non-zero before it wrote a line, for example a Forbidden logs call
            stop_group(self.process)
