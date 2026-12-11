import sqlite3
import unittest
from identity import initialize, authenticate, authorized, token_digest
from audit import append, verify
from topology import topology
from compiler import compile_config


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('CREATE TABLE identity(id INTEGER PRIMARY KEY,salt BLOB,verifier TEXT); CREATE TABLE sessions(token TEXT,expires REAL); CREATE TABLE audit(id INTEGER PRIMARY KEY,action TEXT,detail TEXT,hash TEXT);')
        initialize(self.db, 'example-long-password')

    def tearDown(self):
        self.db.close()

    def test_authentication(self):
        self.assertIsNone(authenticate(self.db, 'incorrect-password'))
        self.assertFalse(authorized(self.db, 'forged'))
        token = authenticate(self.db, 'example-long-password')
        self.assertTrue(authorized(self.db, token))
        self.db.execute('DELETE FROM sessions WHERE token=?', (token_digest(token),))
        self.assertFalse(authorized(self.db, token))

    def test_audit(self):
        append(self.db, 'apply', 'first')
        append(self.db, 'rollback', 'second')
        rows = self.db.execute('SELECT action,detail,hash FROM audit ORDER BY id').fetchall()
        self.assertTrue(verify(rows))
        self.assertFalse(verify([('apply','changed',rows[0][2]),rows[1]]))

    def test_network(self):
        result = topology(compile_config('network n cidr=10.0.0.0/24\ncontainer a depends=n'))
        self.assertEqual(result[0]['endpoints'][0]['address'], '10.0.0.1')
        self.assertEqual(result[0]['egress'], 'deny')
