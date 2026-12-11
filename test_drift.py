import unittest
from compiler import compile_config
from drift import compare


class DriftTests(unittest.TestCase):
    def test_aligned(self):
        source = 'network private'
        self.assertTrue(compare(source, compile_config(source))['aligned'])

    def test_missing(self):
        self.assertEqual(compare('network private', [])['findings'][0]['status'], 'missing')

    def test_unexpected(self):
        result = compare('network other', compile_config('network private'))
        self.assertEqual({r['status'] for r in result['findings']}, {'missing', 'unexpected'})

    def test_changed(self):
        result = compare('server web cpu=2', compile_config('server web cpu=1'))
        self.assertEqual(result['findings'][0]['fields']['cpu'], {'desired': 2, 'observed': 1})
