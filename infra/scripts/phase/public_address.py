"""Look up the public address of one host name at a public resolver.

The pod and the runner resolve the namespace name to its private endpoint. A06 needs the address
that the name has from outside, so the runner asks a public resolver directly (issue 1103).
"""
import http.client
import ipaddress
import secrets
import socket
import struct
import threading
import time
import urllib.request

# Tried in this order until one answer is usable, one time each. HTTPS comes first, because a network
# may refuse outbound port 53.
RESOLVERS = (
    ("cloudflare-https", "https", "https://cloudflare-dns.com/dns-query"),
    ("google-https", "https", "https://dns.google/dns-query"),
    ("cloudflare-tcp", "tcp", "1.1.1.1"),
    ("google-tcp", "tcp", "8.8.8.8"),
)
ATTEMPT_SECONDS = 10
MAX_ANSWER_BYTES = 65535
CONTENT_TYPE = "application/dns-message"


def encode_name(host):
    labels = [label.encode("ascii") for label in host.rstrip(".").split(".")]
    if any(not 0 < len(label) <= 63 for label in labels):
        raise ValueError("name")
    return b"".join(bytes((len(label),)) + label for label in labels) + b"\x00"


def query(identifier, host):
    """One question of type A and class IN, with recursion desired."""
    return struct.pack("!6H", identifier, 0x0100, 1, 0, 0, 0) + encode_name(host) + struct.pack("!2H", 1, 1)


def decode_name(message, offset):
    """(name in lower case, offset after it). A compression pointer must point backwards, so no name loops."""
    labels, end, earliest, length = [], None, offset, 0
    while True:
        size = message[offset]
        if size & 0xC0 == 0xC0:
            target = (size & 0x3F) << 8 | message[offset + 1]
            if target >= earliest:
                raise ValueError("pointer")
            end = end or offset + 2
            offset = earliest = target
            continue
        if size & 0xC0:
            raise ValueError("label")
        offset += 1
        if not size:
            return ".".join(labels), end or offset
        length += size + 1
        if length > 255 or offset + size > len(message):
            raise ValueError("name")
        labels.append(message[offset:offset + size].decode("ascii").lower())
        offset += size


def parse(message, identifier, host):
    """(address, answer count) of a usable answer. ValueError for any other message."""
    if len(message) > MAX_ANSWER_BYTES:
        raise ValueError("size")
    try:
        found, flags, questions, answers = struct.unpack_from("!4H", message)
        # A response, not truncated, with response code 0.
        if found != identifier or not flags & 0x8000 or flags & 0x0200 or flags & 0x000F or questions != 1:
            raise ValueError("header")
        name, offset = decode_name(message, 12)
        if name != host.rstrip(".").lower() or struct.unpack_from("!2H", message, offset) != (1, 1):
            raise ValueError("question")
        offset += 4
        address = None
        for _ in range(answers):
            _, offset = decode_name(message, offset)
            kind, group, _, size = struct.unpack_from("!2HIH", message, offset)
            offset += 10
            data = message[offset:offset + size]
            if len(data) != size:
                raise ValueError("record")
            offset += size
            if address is None and kind == 1 and group == 1 and size == 4:
                candidate = ipaddress.IPv4Address(data)
                if candidate.is_global and not candidate.is_multicast:
                    address = str(candidate)
    except (IndexError, struct.error, UnicodeError) as exception:
        raise ValueError("message") from exception
    # A private answer only would mean that the resolver sees the private zone.
    if address is None:
        raise ValueError("no public address")
    return address, answers


def remaining(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("attempt")
    return left


def https_exchange(url, message, deadline):
    request = urllib.request.Request(url, data=message, method="POST",
                                     headers={"Content-Type": CONTENT_TYPE, "Accept": CONTENT_TYPE})
    with urllib.request.urlopen(request, timeout=remaining(deadline)) as response:
        answer = b""
        while len(answer) <= MAX_ANSWER_BYTES:
            remaining(deadline)
            part = response.read1(MAX_ANSWER_BYTES + 1 - len(answer))
            if not part:
                break
            answer += part
    return answer


def tcp_exchange(address, message, deadline):
    def exactly(stream, count):
        data = b""
        while len(data) < count:
            stream.settimeout(remaining(deadline))
            part = stream.recv(count - len(data))
            if not part:
                raise ValueError("closed")
            data += part
        return data

    with socket.create_connection((address, 53), timeout=remaining(deadline)) as stream:
        stream.sendall(struct.pack("!H", len(message)) + message)
        return exactly(stream, struct.unpack("!H", exactly(stream, 2))[0])


def bounded(exchange, target, message):
    """One exchange within ATTEMPT_SECONDS in total.

    A socket timeout starts again for each address of a name and for each read, and name resolution
    has none. So the exchange runs in its own thread, which is left behind when the time is up.
    """
    deadline, outcome = time.monotonic() + ATTEMPT_SECONDS, []

    def attempt():
        try:
            outcome.append((True, exchange(target, message, deadline)))
        except Exception as exception:  # raised again by the caller
            outcome.append((False, exception))

    thread = threading.Thread(target=attempt, daemon=True)
    thread.start()
    thread.join(ATTEMPT_SECONDS)
    if not outcome:
        raise TimeoutError("attempt")
    answered, value = outcome[0]
    if not answered:
        raise value
    return value


def lookup(host):
    """{address, resolver, answer_count}. No answer gives no address, no resolver and a count of 0."""
    exchanges = {"https": https_exchange, "tcp": tcp_exchange}
    for resolver, transport, target in RESOLVERS:
        identifier = secrets.randbits(16)
        try:
            answer = bounded(exchanges[transport], target, query(identifier, host))
            address, count = parse(answer, identifier, host)
        except (OSError, ValueError, http.client.HTTPException):
            continue
        return {"address": address, "resolver": resolver, "answer_count": count}
    return {"address": None, "resolver": None, "answer_count": 0}
