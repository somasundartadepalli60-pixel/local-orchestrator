import unittest
from compiler import compile_config
from reconciliation import plan
from runtime import NativeRuntime, SimulationRuntime
from router import inspect_networks

class Modules(unittest.TestCase):
    def test_order(self):
        self.assertEqual([r['name'] for r in compile_config('server app depends=net\nnetwork net')],['net','app'])
    def test_duplicate_property(self):
        with self.assertRaises(ValueError): compile_config('server app cpu=1 cpu=2')
    def test_cycle(self):
        with self.assertRaises(ValueError): compile_config('server a depends=b\nserver b depends=a')
    def test_native_denied(self):
        with self.assertRaises(RuntimeError): NativeRuntime().apply([])
    def test_overlap(self):
        self.assertTrue(inspect_networks(compile_config('network a cidr=10.0.0.0/24\nnetwork b cidr=10.0.0.0/25')))
    def test_simulation(self):
        desired=compile_config('microvm app cpu=2 ram=4')
        self.assertEqual(plan([],SimulationRuntime().apply(desired))[0]['action'],'create')
