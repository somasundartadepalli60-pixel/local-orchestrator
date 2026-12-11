import unittest
from compiler import compile_config
from resilience import assess


class ResilienceTests(unittest.TestCase):
    def setUp(self):
        self.resources = compile_config('network net\nserver db cpu=2 ram=4 depends=net\ncontainer app cpu=1 ram=2 depends=db\nserver unrelated cpu=3')

    def test_transitive_dependencies(self):
        result = assess(self.resources, 'app')
        self.assertEqual(result['required_dependencies'], ['db', 'net'])

    def test_capacity_at_risk(self):
        scenario = assess(self.resources, 'app')['scenarios'][0]
        self.assertEqual(scenario['failed'], 'net')
        self.assertEqual(scenario['cpu_at_risk'], 3)
        self.assertEqual(scenario['ram_at_risk'], 6)
        self.assertNotIn('unrelated', scenario['affected'])

    def test_independent_resource(self):
        result = assess(self.resources, 'unrelated')
        self.assertEqual(result['required_dependencies'], [])
        self.assertEqual(len(result['scenarios']), 1)

    def test_unknown_resource(self):
        with self.assertRaises(ValueError):
            assess(self.resources, 'missing')
