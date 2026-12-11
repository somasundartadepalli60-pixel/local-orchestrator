import unittest
from . import test_api, recovery_limits
from .store import Store
import tempfile
from pathlib import Path


class RecoveryLimitTests(unittest.TestCase):
    setUp = test_api.ApiTests.setUp
    login = test_api.ApiTests.login

    def test_failed_attempts_persist_and_block_valid_code(self):
        self.login()
        code = self.client.post('/api/account/recovery-codes', json={'password':'long admin password'}).json()['codes'][0]
        body = {'username':'admin', 'code':'0'*40, 'new_password':'replacement password'}
        for _ in range(5):
            self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 403)
        body['code'] = code
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 429)
        self.assertEqual(self.login().status_code, 200)

    def test_window_expiry_and_account_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory)/'test.db')
            store.initialize()
            with store.transaction() as db:
                for _ in range(5):
                    recovery_limits.failure(db, 'Alice', now=100)
                self.assertFalse(recovery_limits.allowed(db, 'alice', now=399))
                self.assertTrue(recovery_limits.allowed(db, 'bob', now=399))
                self.assertTrue(recovery_limits.allowed(db, 'alice', now=400))
                recovery_limits.failure(db, 'alice', now=400)
                self.assertTrue(recovery_limits.allowed(db, 'alice', now=400))
