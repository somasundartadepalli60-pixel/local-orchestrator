import unittest
from compiler import compile_config
from maintenance import maintenance_plan


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.resources = compile_config('network net\nserver web cpu=2 ram=4 depends=net\ncontainer app cpu=1 ram=2 depends=web\nserver other cpu=1 ram=1')

    def test_shutdown_order(self):
        result = maintenance_plan(self.resources, ['net'])
        self.assertEqual(result['shutdown_waves'], [['app'], ['web'], ['net']])
        self.assertEqual(result['startup_waves'], [['net'], ['web'], ['app']])

    def test_unrelated_resource_excluded(self):
        result = maintenance_plan(self.resources, ['web'])
        self.assertEqual(result['additional_affected'], ['app'])
        self.assertEqual(result['cpu_unavailable'], 3)
        self.assertEqual(result['ram_unavailable'], 6)

    def test_unknown_resource(self):
        with self.assertRaises(ValueError):
            maintenance_plan(self.resources, ['missing'])

    def test_invalid_selection(self):
        for selection in ('web', [], [None]):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                maintenance_plan(self.resources, selection)
