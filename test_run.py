import unittest
from run import compile_config,plan
class Tests(unittest.TestCase):
    def test_order(self):
        self.assertEqual([r['name'] for r in compile_config('server a depends=b\nnetwork b')],['b','a'])
    def test_cycle(self):
        with self.assertRaises(ValueError): compile_config('server a depends=a')
    def test_missing(self):
        with self.assertRaises(ValueError): compile_config('server a depends=b')
    def test_plan(self):
        self.assertEqual(plan([],compile_config('server a')),[{'action':'create','name':'a'}])
if __name__=='__main__': unittest.main()
