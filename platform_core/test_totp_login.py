import tempfile
import unittest
from pathlib import Path
from .store import Store
from .security import register, login
from .secret_vault import SecretVault
from .totp_enrollment import begin, confirm
from .totp import code_at


class TotpLoginTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Store(Path(temp.name) / 'login.db')
        self.store.initialize()
        self.vault = SecretVault(SecretVault.generate_key())
        with self.store.transaction() as db:
            account = register(db, 'alice', 'long test password')
            self.secret = begin(db, self.vault, account, 300)
            self.assertTrue(confirm(db, self.vault, account, code_at(self.secret, 10), 300))

    def attempt(self, otp=None, vault=None, now=330):
        with self.store.transaction() as db:
            return login(db, 'alice', 'long test password', now, otp=otp, vault=vault)

    def test_requires_otp_and_vault(self):
        self.assertIsNone(self.attempt(vault=self.vault))
        self.assertIsNone(self.attempt(code_at(self.secret, 11)))
        self.assertIsNotNone(self.attempt(code_at(self.secret, 11), self.vault))
        self.assertIsNone(self.attempt(code_at(self.secret, 11), self.vault))

    def test_missing_otp_counts_toward_lockout(self):
        for _ in range(5):
            self.assertIsNone(self.attempt(vault=self.vault))
        self.assertIsNone(self.attempt(code_at(self.secret, 11), self.vault))
        self.assertIsNotNone(self.attempt(code_at(self.secret, 21), self.vault, 630))
