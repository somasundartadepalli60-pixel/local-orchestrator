import unittest
from run import compile_config
from analysis_engine import analyze, failure_impact, compare_networks


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.resources = compile_config('network net\nserver web cpu=4 ram=8 depends=net\ncontainer app cpu=2 ram=4 depends=web')

    def test_capacity(self):
        result = analyze(self.resources, 4, 8)
        self.assertEqual(result['cpu_percent'], 150)
        self.assertEqual(len(result['findings']), 2)

    def test_depth(self):
        self.assertEqual(analyze(self.resources)['depth']['app'], 3)

    def test_failure(self):
        self.assertEqual(failure_impact(self.resources, 'web')['affected'], ['app', 'web'])

    def test_unknown_failure(self):
        with self.assertRaises(ValueError):
            failure_impact(self.resources, 'missing')

    def test_overlap(self):
        self.assertTrue(compare_networks('10.0.0.0/24', '10.0.0.128/25')['overlap'])
        self.assertFalse(compare_networks('10.0.0.0/24', '10.0.1.0/24')['overlap'])

    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            analyze(self.resources, 0, 8)
