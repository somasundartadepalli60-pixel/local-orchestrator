import unittest
from compiler import compile_config
from critical_path import estimate


class CriticalPathTests(unittest.TestCase):
    def setUp(self):
        self.resources = compile_config('network net\nserver web depends=net\ncontainer app depends=web\nstorage disk depends=net')

    def test_parallel_path(self):
        result = estimate(self.resources, {'disk': 10}, 20)
        self.assertEqual(result['duration_seconds'], 60)
        self.assertEqual(result['critical_path'], ['net', 'web', 'app'])
        self.assertEqual(next(t['slack'] for t in result['tasks'] if t['name']=='disk'), 30)

    def test_empty(self):
        self.assertEqual(estimate([], {})['duration_seconds'], 0)

    def test_invalid_duration(self):
        for value in (True, -1, 86401, '10'):
            with self.assertRaises(ValueError):
                estimate(self.resources, {'web': value})

    def test_unknown_resource(self):
        with self.assertRaises(ValueError):
            estimate(self.resources, {'unknown': 10})
