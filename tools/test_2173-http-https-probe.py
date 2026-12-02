#!/usr/bin/env python3
"""Offline contract for the P24-82 HTTP probe: python -I tools/test_2173-http-https-probe.py."""
import contextlib
import importlib.util
import io
import pathlib
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('probe', pathlib.Path(__file__).with_name('2173-http-https-probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def response(status=200, sha='a', text='b', error=''):
    return {'status': status, 'sha': sha, 'text': text, 'error': error,
            'bytes': 1, 'location': '', 'final': '', 'url': ''}


class ProbeContract(unittest.TestCase):
    def test_twin(self):
        self.assertEqual(probe.twin('http://example.org/a'), 'https://example.org/a')
        with self.assertRaises(ValueError):
            probe.twin('https://example.org/')

    def test_visible_and_masked(self):
        self.assertEqual(probe.visible_text(b'<p>Hello &amp; world</p><script>hidden</script><!-- x -->'), 'Hello & world')
        self.assertEqual(probe.masked('a ' + 'x' * 24), 'a <jeton>')

    def test_verdicts(self):
        self.assertEqual(probe.verdict(response(), response()), 'identiques')
        self.assertIn('contenu non établi', probe.verdict(response(), response(sha='other')))
        self.assertEqual(probe.verdict(response(), response(sha='other', text='other')), 'diffèrent')
        self.assertEqual(probe.verdict(response(), response(status=301)), 'non comparables')
        self.assertEqual(probe.verdict(response(), response(error='timeout')), 'non comparables')

    def test_pairs(self):
        self.assertEqual(len(probe.PAIRS), 5)
        self.assertEqual(probe.PAIRS[2][2], 'https://www.argumentum.games/fallacies/fallacies.html')

    def test_error_on_any_repeated_read_is_returned(self):
        with patch.object(probe, 'probe', side_effect=[response(), response(error='timeout')]), patch.object(probe.time, 'sleep'):
            self.assertEqual(probe.read('http://example.org', 2, False)[0]['error'], 'timeout')

    def test_command_exit_distinguishes_difference_from_error(self):
        for second, expected in ((response(sha='other', text='other'), 0), (response(error='timeout'), 1)):
            with self.subTest(expected=expected), patch.object(probe, 'read', side_effect=[(response(), 1, 1), (second, 1, 1)]), patch.object(probe.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe.main(['http://example.org']), expected)


if __name__ == '__main__':
    unittest.main()
