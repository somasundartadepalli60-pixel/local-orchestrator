from contextlib import closing
import unittest
import sqlite3
import json
from compiler import compile_config
from network_policy import evaluate, subnet_capacity
from scheduling import schedule
from revision_tools import compare_revisions, export_revision
import throttling


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.resources = compile_config('network n cidr=10.0.0.0/24\ncontainer a depends=n\ncontainer b depends=n\nnetwork m cidr=10.1.0.0/24\ncontainer c depends=m')
        self.rule = dict(source='a',destination='b',protocol='tcp',port=443,action='allow')

    def test_default_deny(self):
        self.assertEqual(evaluate(self.resources,'a','b','tcp',443,[])['decision'],'deny')

    def test_explicit_allow(self):
        self.assertEqual(evaluate(self.resources,'a','b','tcp',443,[self.rule])['decision'],'allow')

    def test_first_match(self):
        deny = dict(self.rule,action='deny')
        self.assertEqual(evaluate(self.resources,'a','b','tcp',443,[deny,self.rule])['decision'],'deny')

    def test_segmentation(self):
        rule = dict(self.rule,destination='c')
        self.assertEqual(evaluate(self.resources,'a','c','tcp',443,[rule])['decision'],'deny')

    def test_invalid_rule(self):
        with self.assertRaises(ValueError):
            evaluate(self.resources,'a','b','tcp',443,[dict(self.rule,port=True)])

    def test_subnet(self):
        self.assertEqual(subnet_capacity('10.0.0.0/24',255)['fits'],False)
        self.assertEqual(subnet_capacity('10.0.0.0/31',2)['usable'],'2')


class SchedulingTests(unittest.TestCase):
    def test_dependency_rejection(self):
        resources = compile_config('server a cpu=5\ncontainer b depends=a')
        result = schedule(resources,4,8)
        self.assertEqual(result['rejected']['b'],'Dependency rejected')

    def test_waves(self):
        resources = compile_config('server a cpu=2\ncontainer b cpu=1 depends=a')
        result = schedule(resources,4,8)
        self.assertEqual(result['waves'],[['a'],['b']])
        self.assertEqual(result['remaining_cpu'],1)


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE revisions(id INTEGER PRIMARY KEY,payload TEXT)')
        for source in ('network n cidr=10.0.0.0/24','network n cidr=10.0.0.0/24\nserver a cpu=2 depends=n'):
            self.db.execute('INSERT INTO revisions(payload) VALUES (?)',(json.dumps(compile_config(source)),))

    def test_round_trip(self):
        result = export_revision(self.db,2)
        self.assertEqual(len(compile_config(result['source'])),2)

    def test_compare(self):
        result = compare_revisions(self.db,1,2)
        self.assertNotEqual(result['before_digest'],result['after_digest'])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            export_revision(self.db,99)


class ThrottleTests(unittest.TestCase):
    def test_lock_and_reset(self):
        with closing(sqlite3.connect(':memory:')) as db, db:
            throttling.initialize(db)
            for _ in range(5):
                throttling.record(db,False,100)
            self.assertFalse(throttling.allowed(db,101))
            self.assertTrue(throttling.allowed(db,103))
            throttling.record(db,True,103)
            self.assertTrue(throttling.allowed(db,103))
