import tempfile
import unittest
from pathlib import Path
from .store import Store
from .secret_vault import SecretVault
from .security import Conflict
from .totp import code_at
from .totp_enrollment import begin, confirm, verify


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / 'test.db')
        self.store.initialize()
        self.vault = SecretVault(SecretVault.generate_key())
        with self.store.transaction() as db:
            db.execute("INSERT INTO accounts(id,username,verifier) VALUES(1,'alice','unused'),(2,'bob','unused')")

    def test_encrypted_enrollment_and_persistent_replay(self):
        with self.store.transaction() as db:
            secret = begin(db, self.vault, 1, 300)
            self.assertNotIn(secret, db.execute('SELECT envelope FROM account_totp').fetchone()[0])
            self.assertFalse(verify(db, self.vault, 1, code_at(secret, 10), 300))
            self.assertTrue(confirm(db, self.vault, 1, code_at(secret, 10), 300))
        with self.store.transaction() as db:
            self.assertFalse(verify(db, self.vault, 1, code_at(secret, 10), 300))
            self.assertTrue(verify(db, self.vault, 1, code_at(secret, 11), 330))
        with self.store.transaction() as db:
            self.assertFalse(verify(db, self.vault, 1, code_at(secret, 11), 330))
            with self.assertRaises(Conflict):
                begin(db, self.vault, 1, 330)

    def test_expired_enrollment(self):
        with self.store.transaction() as db:
            secret = begin(db, self.vault, 1, 300)
            self.assertFalse(confirm(db, self.vault, 1, code_at(secret, 20), 600))

    def test_account_isolation_and_disabled_account(self):
        with self.store.transaction() as db:
            secret = begin(db, self.vault, 1, 300)
            self.assertFalse(confirm(db, self.vault, 2, code_at(secret, 10), 300))
            self.assertTrue(confirm(db, self.vault, 1, code_at(secret, 10), 300))
            db.execute('UPDATE accounts SET enabled=0 WHERE id=1')
            self.assertFalse(verify(db, self.vault, 1, code_at(secret, 11), 330))
