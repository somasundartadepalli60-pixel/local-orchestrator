from contextlib import closing
import sqlite3
import unittest
import approvals
from compiler import compile_config
from diagnostics import capabilities
from language import lex


class Extensions(unittest.TestCase):
    def test_blocks(self):
        result = compile_config('network "n" { cidr="10.0.0.0/24" } container "c" { cpu=2 network=network.n }')
        self.assertEqual(result[1]['depends'], ['n'])

    def test_bad_reference(self):
        with self.assertRaises(ValueError):
            compile_config('container "c" { network=network.missing }')

    def test_bad_token(self):
        with self.assertRaises(ValueError):
            lex('@')

    def test_duplicate_property(self):
        with self.assertRaises(ValueError):
            compile_config('container "c" { cpu=2 cpu=3 }')

    def test_approval(self):
        with closing(sqlite3.connect(':memory:')) as db, db:
            db.execute('CREATE TABLE revisions(id INTEGER PRIMARY KEY)')
            approvals.initialize(db)
            token = approvals.issue(db, [])
            with self.assertRaises(ValueError):
                approvals.consume(db, token, ['changed'])
            approvals.consume(db, token, [])
            with self.assertRaises(ValueError):
                approvals.consume(db, token, [])
            token = approvals.issue(db, [])
            db.execute('INSERT INTO revisions DEFAULT VALUES')
            with self.assertRaises(ValueError):
                approvals.consume(db, token, [])

    def test_diagnostics(self):
        with closing(sqlite3.connect(':memory:')) as db, db:
            self.assertFalse(capabilities(db)['native_execution_enabled'])
