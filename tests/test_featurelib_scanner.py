"""The in-place JSON scanner (featurelib.value_end and friends) jumps between interesting bytes with a regex. It has to
stop exactly where the old byte-by-byte scanner did, on valid, odd and truncated input alike."""
import pathlib
import random
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # synth.py, when run on its own

import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import featurelib as fl

_Q, _BS = 0x22, 0x5c
_OPEN, _CLOSE = b'{[', b'}]'


def old_string_end(t, i):
    i += 1
    while True:
        c = t[i]
        if c == _BS:
            i += 2
        elif c == _Q:
            return i + 1
        else:
            i += 1


def old_value_end(t, i):
    c = t[i]
    if c == _Q:
        return old_string_end(t, i)
    if c in _OPEN:
        depth = 0
        while True:
            c = t[i]
            if c == _Q:
                i = old_string_end(t, i)
                continue
            if c in _OPEN:
                depth += 1
            elif c in _CLOSE:
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
    j = i
    while t[j] not in b',}]':
        j += 1
    if j == i:
        raise fl.FeatureError('layout_changed')
    return j


def outcome(fn, *a):
    try:
        return ('ok', fn(*a))
    except IndexError:
        return ('IndexError',)
    except fl.FeatureError as e:
        return ('FeatureError', str(e))


ALPHABET = [b'{', b'}', b'[', b']', b'"', b'\\', b',', b':', b'1', b'-2.5', b'true', b'null', b'a', b' ', b'"k"', b'"a\\"b"', b'"\\\\"',
            b'{"$data":[1,2,3]}', b'[[],{}]', b'"{[]}"']


class Scanner(unittest.TestCase):
    def test_random_documents_agree_with_the_old_scanner(self):
        rnd = random.Random(20260202)
        checked = 0
        for _ in range(4000):
            t = b''.join(rnd.choice(ALPHABET) for _ in range(rnd.randint(1, 40)))
            for i in range(len(t) + 1):
                self.assertEqual(outcome(fl.value_end, t, i), outcome(old_value_end, t, i), (t, i))
                checked += 1
        self.assertGreater(checked, 100000)

    def test_truncated_valid_documents(self):
        doc = b'{"$a":{"$content":"int_array","$data":[1,2,3]},"$b":"x\\"y]}","$c":[{"$d":true},[],{}],"$e":-12.50}'
        self.assertEqual(fl.value_end(doc, 0), len(doc))
        for n in range(len(doc)):
            cut = doc[:n]
            for i in range(n + 1):
                self.assertEqual(outcome(fl.value_end, cut, i), outcome(old_value_end, cut, i), (cut, i))

    def test_strings_with_escapes(self):
        for t in (b'"abc"', b'"a\\"bc"', b'"a\\\\"', b'"a\\\\\\""', b'""', b'"\\', b'"a', b'"a\\"', b'"\\\\'):
            for i in range(len(t)):
                if t[i] == _Q:
                    self.assertEqual(outcome(fl._string_end, t, i), outcome(old_string_end, t, i), (t, i))

    def test_members_and_elements_still_read_a_document(self):
        t = b'{"$a":[1,{"$b":"]"},"}"],"$c":{"$d":null},"$e":7}'
        self.assertEqual([(k, t[s:e]) for k, s, e in fl.members(t, 0)],
                         [('$a', b'[1,{"$b":"]"},"}"]'), ('$c', b'{"$d":null}'), ('$e', b'7')])
        self.assertEqual([t[s:e] for s, e in fl.elements(t, t.index(b"["))], [b'1', b'{"$b":"]"}', b'"}"'])


if __name__ == '__main__':
    unittest.main()
