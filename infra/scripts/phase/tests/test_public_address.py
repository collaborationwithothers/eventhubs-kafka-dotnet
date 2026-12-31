"""The DNS messages here are built by the test, in the RFC 1035 format that the plan assumes (issue 1103)."""
import importlib.util
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('public_address_tests', Path(__file__).resolve().parents[1] / 'public_address.py')
dns = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dns)

HOST = 'synthetic.servicebus.windows.net'
QUESTION = dns.encode_name(HOST) + struct.pack('!2H', 1, 1)


def record(kind, data, name=b'\xc0\x0c'):
    return name + struct.pack('!2HIH', kind, 1, 60, len(data)) + data


def address(value, kind=1):
    return record(kind, bytes(int(part) for part in value.split('.')))


CNAME = record(5, dns.encode_name('one.synthetic.net'))


def message(identifier=7, flags=0x8180, question=QUESTION, answers=(CNAME, CNAME, address('20.0.0.1'))):
    return struct.pack('!6H', identifier, flags, 1, len(answers), 0, 0) + question + b''.join(answers)


class ParseTests(unittest.TestCase):
    def test_first_global_address_after_aliases_is_used(self):
        answer = message(answers=(CNAME, address('10.0.0.4'), address('20.0.0.1'), address('20.0.0.2')))
        self.assertEqual(('20.0.0.1', 4), dns.parse(answer, 7, HOST))
        self.assertEqual(('20.0.0.1', 3), dns.parse(message(), 7, HOST.upper()))

    def test_unusable_answers_are_refused(self):
        loop = message(answers=(b'\xc0' + bytes((12 + len(QUESTION),)) + struct.pack('!2HIH', 1, 1, 60, 4) + b'\x14\x00\x00\x01',))
        cases = {
            'wrong ID': message(identifier=8),
            'wrong question': message(question=dns.encode_name('other.servicebus.windows.net') + struct.pack('!2H', 1, 1)),
            'wrong type': message(question=dns.encode_name(HOST) + struct.pack('!2H', 28, 1)),
            'not a response': message(flags=0x0100),
            'response code 3': message(flags=0x8183),
            'truncated': message(flags=0x8380),
            'no A record': message(answers=(CNAME,)),
            'private A record': message(answers=(address('10.0.0.4'),)),
            'multicast A record': message(answers=(address('224.0.0.1'),)),
            '65536 bytes': message() + b'\x00' * (65536 - len(message())),
            'pointer loop': loop,
            'cut short': message()[:-1],
            'empty': b'',
        }
        for name, answer in cases.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                dns.parse(answer, 7, HOST)
        self.assertEqual('20.0.0.1', dns.parse(message() + b'\x00' * (65535 - len(message())), 7, HOST)[0])

    def test_query_asks_one_recursive_a_question(self):
        self.assertEqual(struct.pack('!6H', 7, 0x0100, 1, 0, 0, 0) + QUESTION, dns.query(7, HOST))


class LookupTests(unittest.TestCase):
    def lookup(self, behaviour):
        asked = []

        def exchange(target, sent, _deadline):
            identifier = struct.unpack('!H', sent[:2])[0]
            self.assertEqual(dns.query(identifier, HOST), sent)
            asked.append(target)
            result = behaviour[len(asked) - 1]
            if isinstance(result, Exception):
                raise result
            return message(identifier=identifier, **result)

        with patch.object(dns, 'https_exchange', exchange), patch.object(dns, 'tcp_exchange', exchange):
            return dns.lookup(HOST), asked

    def test_next_resolver_is_asked_after_each_failure(self):
        for name, failure in (('timeout', TimeoutError()), ('refused', OSError()), ('unusable', {'flags': 0x8183})):
            with self.subTest(name=name):
                found, asked = self.lookup([failure, {}])
                self.assertEqual({'address': '20.0.0.1', 'resolver': 'google-https', 'answer_count': 3}, found)
                self.assertEqual(['https://cloudflare-dns.com/dns-query', 'https://dns.google/dns-query'], asked)

    def test_all_four_failing_gives_no_address(self):
        found, asked = self.lookup([OSError()] * 4)
        self.assertEqual({'address': None, 'resolver': None, 'answer_count': 0}, found)
        self.assertEqual(['https://cloudflare-dns.com/dns-query', 'https://dns.google/dns-query', '1.1.1.1', '8.8.8.8'], asked)


if __name__ == '__main__':
    unittest.main()
