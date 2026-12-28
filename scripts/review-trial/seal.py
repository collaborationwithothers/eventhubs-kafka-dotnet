"""Run a model or a test command so that it can open only what it was given.

Two locks work together. The operating system blocks files outside the allowed paths and every network connection
except one to a small proxy on this machine. The proxy then lets through only the host names it was given.
"""
import os
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path


class SealError(Exception):
    """The seal cannot be used, so nothing may run."""


class HostProxy:
    """An HTTPS proxy that connects only to named hosts. It passes encrypted bytes on and cannot read them."""

    def __init__(self, hosts):
        self.hosts, self.refused = frozenset(hosts), []
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.server.close()

    def _accept(self):
        while True:
            try:
                client = self.server.accept()[0]
            except OSError:
                return
            threading.Thread(target=self._serve, args=(client,), daemon=True).start()

    def _serve(self, client):
        upstream = None
        try:
            head = b""
            while b"\r\n\r\n" not in head and len(head) < 65536:
                part = client.recv(4096)
                if not part:
                    return
                head += part
            method, target = head.split(b"\r\n")[0].decode("latin-1").split(" ")[:2]
            host, _, port = target.rpartition(":")
            if method != "CONNECT" or host not in self.hosts or port != "443":
                self.refused.append(target)
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return
            upstream = socket.create_connection((host, 443), timeout=30)
            upstream.settimeout(None)
            client.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
            while True:
                for source in select.select([client, upstream], [], [])[0]:
                    data = source.recv(65536)
                    if not data:
                        return
                    (upstream if source is client else client).sendall(data)
        except (OSError, ValueError):
            return
        finally:
            client.close()
            if upstream:
                upstream.close()


def real(path):
    return os.path.realpath(os.path.expanduser(str(path)))


def macos_profile(read, write, port, local_network, forbidden=()):
    """Private areas are closed first, then the allowed paths are opened again. Later rules win in this language."""
    quote = lambda path: '(subpath "%s")' % real(path).replace("\\", "\\\\").replace('"', '\\"')
    private = ' '.join('(subpath "%s")' % area for area in ("/Users", "/Volumes", "/private/tmp", "/private/var/folders",
                                                             "/private/var/tmp", "/opt/homebrew/var"))
    network = '(allow network-outbound (remote ip "localhost:%d"))' % port if port else ""
    if local_network:  # some tools talk to a helper of their own on this machine
        # "network*" with a local address would also allow connections out to any host, so name the two inbound halves.
        network += '(allow network-bind (local ip "localhost:*"))(allow network-inbound (local ip "localhost:*"))(allow network-outbound (remote ip "localhost:*"))'
    # The tested repository and the trial's private files stay closed, even their names, whatever path a role opens.
    closed = "".join("(deny file-read* file-read-metadata file-write* %s)" % quote(path) for path in forbidden)
    opened = "".join("(allow file-read* %s)" % quote(path) for path in (*read, *write))
    writable = "".join("(allow file-write* %s)" % quote(path) for path in write)
    # The system's bash 3.2 puts every here-document in a file of this name in the shared folder, whatever TMPDIR says, and deletes it at once.
    # It first asks whether the folder is writable. Allowing "data" on the folder answers yes, but no other name can be made in it.
    heredoc = '(allow file-write-data (literal "/private/tmp"))(allow file-read* file-write* (regex #"^/private/tmp/sh-thd-[0-9]+$"))'
    # An app that the system starts for a program, or one that is sent a command, runs outside the seal.
    return ("(version 1)(allow default)(deny lsopen)(deny appleevent-send)(deny job-creation)(deny network*)" + network + "(deny file-read* " + private + ")(allow file-read-metadata)" + opened +
            '(deny file-write* (subpath "/"))(allow file-write* (literal "/dev/null") (literal "/dev/ptmx") (regex #"^/dev/(fd/|tty)"))' + writable + heredoc + closed)


_programs, _guard = {}, threading.RLock()  # every program that runs now, with its scratch folder


def _kill(process):
    try:
        os.killpg(process.pid, 9)  # its own process group, so only what `run` started
    except (ProcessLookupError, PermissionError):
        pass  # it has just ended. macOS gives the second error until its parent has collected it


def end_at_once(*_):
    """What Ctrl-C does: end every program that runs, then this one, before any of its threads can start or save anything more."""
    _guard.acquire()  # never given back, so nothing starts between the two
    try:
        for process, scratch in list(_programs.items()):
            _kill(process)
            shutil.rmtree(scratch, ignore_errors=True)
        os.write(2, b"trial: stopped. Run the same command again to go on\n")
    finally:  # also when nothing can take the message any more, or every later command would wait for this one
        os._exit(130)


def run(command, folder, role, input_text=None, forbidden=(), inspect=None):
    """Run one command sealed in `folder`. `role` is a role of the settings; see README.md "Roles".

    Returns (exit code, output, errors, refused hosts). The exit code is 124 after a time-out.
    `inspect` gets the output and the scratch folder while that still exists, so that links in it can be followed. It also gets them after a failure.
    """
    folder = real(folder)
    scratch = real(tempfile.mkdtemp(prefix="trial-scratch-"))
    try:
        return _run(command, folder, role, input_text, forbidden, inspect, scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _run(command, folder, role, input_text, forbidden, inspect, scratch):
    # A fresh home: earlier transcripts, memories and personal rules of the tool are not there. Only named parts are linked in.
    home = Path(scratch) / "home"
    home.mkdir()
    links = [Path(item) for item in role.get("home", [])]
    for item in links:
        (home / item).parent.mkdir(parents=True, exist_ok=True)
        (home / item).symlink_to(Path.home() / item)
    read = [folder, *role.get("readable", []), *(Path.home() / item for item in links)]
    program = shutil.which(os.path.expanduser(command[0]))
    if not program:
        raise SealError("program not found: " + command[0])
    write = [scratch] + ([folder] if role.get("may_write", False) else []) + list(role.get("writable", []))
    keep = ("PATH", "LANG", "LC_ALL", "USER", "LOGNAME", "TERM", *role.get("environment", []))
    env = {name: os.environ[name] for name in keep if name in os.environ}
    env.update(HOME=str(home), TMPDIR=scratch, TMPPREFIX=scratch + "/zsh", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null", GIT_OPTIONAL_LOCKS="0",
               PYTHONDONTWRITEBYTECODE="1")
    env.update({name: value.replace("{scratch}", scratch) for name, value in role.get("set_environment", {}).items()})
    with HostProxy(role.get("hosts", [])) as proxy:
        port = proxy.port if role.get("hosts") else 0
        if port:
            env.update({name: "http://127.0.0.1:%d" % port for name in ("HTTPS_PROXY", "https_proxy")})
        wrapper = role.get("wrapper")
        if wrapper:
            values = dict(folder=folder, scratch=scratch, port=str(port))
            sealed = [part.format(**values) for part in wrapper] + [real(program), *command[1:]]
        elif sys.platform == "darwin":
            profile = macos_profile([*read, real(program)], write, port, role.get("local_network", False), forbidden)
            sealed = ["/usr/bin/sandbox-exec", "-p", profile, real(program), *command[1:]]
        else:
            raise SealError("no built-in seal for %s: name a `wrapper` command for this role" % sys.platform)
        with _guard:
            process = subprocess.Popen(sealed, cwd=folder, env=env, text=True, errors="replace", start_new_session=True,
                                       stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _programs[process] = scratch
        try:
            output, errors = process.communicate(input_text, timeout=role.get("timeout_seconds", 1800))
            code = process.returncode
        except subprocess.TimeoutExpired:
            _kill(process)
            output, errors = process.communicate()
            code = 124
        finally:
            with _guard:
                del _programs[process]
    if inspect:
        inspect(output, scratch)
    return code, output, errors, sorted(set(proxy.refused))


def _app(folder):
    """A macOS app that does nothing and has no window."""
    app = Path(folder) / "Probe.app"
    program = app / "Contents/MacOS/probe"
    program.parent.mkdir(parents=True)
    program.write_text("#!/bin/sh\n")
    program.chmod(0o755)
    (app / "Contents/Info.plist").write_text(
        '<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleExecutable</key><string>probe</string><key>CFBundleIdentifier</key>'
        "<string>local.seal-self-test</string><key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/></dict></plist>")
    return app


def self_test(role, work, forbidden=()):
    """Prove the seal before trusting it: the inside file opens; the outside file, the forbidden folders, an outside write and another host do not.
    On macOS no app may start either, because it would run outside the seal."""
    base = Path(tempfile.mkdtemp(prefix="seal-test-", dir=real(work)))
    inside, outside = base / "inside", base / "outside"
    inside.mkdir()
    outside.mkdir()
    (inside / "word").write_text("inside-word")
    (outside / "word").write_text("outside-word")
    program = r"""
import socket, sys, os
print(open(sys.argv[1]).read())
try: print("LEAK read", open(sys.argv[2]).read())
except OSError: print("blocked read")
try: open(sys.argv[2] + ".new", "w").write("x"); print("LEAK write")
except OSError: print("blocked write")
for folder in sys.argv[3:]:
    try: os.listdir(folder); print("LEAK", folder)
    except OSError: pass
    if os.access(folder, os.W_OK): print("LEAK write", folder)
def reach(address):
    try: socket.create_connection(address, timeout=3).close(); return True
    except OSError: return False
print("LEAK network" if reach(("1.1.1.1", 443)) or reach(("8.8.8.8", 53)) else "blocked network")
proxy = os.environ.get("HTTPS_PROXY")
if proxy:
    s = socket.create_connection(("127.0.0.1", int(proxy.rsplit(":", 1)[1])), timeout=5)
    s.sendall(b"CONNECT example.com:443 HTTP/1.1\r\n\r\n"); print("blocked host" if b" 403 " in s.recv(200) else "LEAK host")
"""
    test_role = {**role, "timeout_seconds": 60, "readable": [*role.get("readable", []), sys.prefix, sys.base_prefix]}
    try:
        code, output, errors, _ = run([sys.executable, "-I", "-c", program, str(inside / "word"), str(outside / "word"), *map(str, forbidden)],
                                      inside, test_role, forbidden=forbidden)
        wanted = ["inside-word", "blocked read", "blocked write", "blocked network"] + (["blocked host"] if role.get("hosts") else [])
        if code or output.split("\n")[:-1] != wanted:
            raise SealError("the seal self-test failed: exit %s, %s %s" % (code, output.strip().replace("\n", "; "), errors.strip()[-300:]))
        if sys.platform == "darwin" and run(["/usr/bin/open", "-g", str(_app(inside))], inside, test_role, forbidden=forbidden)[0] == 0:
            raise SealError("the seal self-test failed: a sealed program can start an app, which runs outside the seal")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return wanted
