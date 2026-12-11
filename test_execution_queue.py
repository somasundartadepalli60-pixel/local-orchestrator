import unittest
from compiler import compile_config
from execution_queue import preview


class ExecutionQueueTests(unittest.TestCase):
    def setUp(self):
        self.resources = compile_config('network net\nserver a depends=net\nserver b depends=net\ncontainer app depends=a,b')

    def test_single_worker(self):
        result = preview(self.resources, {}, 10, 1)
        self.assertEqual(result['duration_seconds'], 40)
        self.assertEqual(result['worker_utilization'], 1)

    def test_parallel_workers(self):
        result = preview(self.resources, {}, 10, 2)
        self.assertEqual(result['duration_seconds'], 30)
        self.assertEqual(result['unlimited_lower_bound'], 30)
        tasks = {task['name']: task for task in result['tasks']}
        self.assertEqual(tasks['a']['start'], tasks['b']['start'])
        self.assertEqual(tasks['app']['start'], 20)

    def test_empty(self):
        self.assertEqual(preview([], {}, 10, 2)['worker_utilization'], 0)

    def test_invalid_workers(self):
        for workers in (0, True, 129, '2'):
            with self.assertRaises(ValueError):
                preview(self.resources, {}, 10, workers)
