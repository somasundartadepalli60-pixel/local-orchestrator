import os
import tempfile
import unittest
from pathlib import Path
from .api import create_app
from .store import Store
from .security import register
from .startup_vault import open_vault
from .key_store import KeyStoreError
from .totp_enrollment import begin


@unittest.skipUnless(os.name == 'posix', 'POSIX key permissions required')
class StartupVaultTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = Store(self.root / 'platform.db')
        self.store.initialize()
        self.directory = self.root / 'keys'
        vault = open_vault(self.store, self.directory)
        with self.store.transaction() as db:
            account = register(db, 'alice', 'long test password')
            begin(db, vault, account)

    def test_restart(self):
        self.assertIsNotNone(create_app(self.store.path, key_directory=self.directory))

    def test_missing_key_not_recreated(self):
        key = self.directory / 'vault.key'
        key.unlink()
        with self.assertRaises(KeyStoreError):
            create_app(self.store.path, key_directory=self.directory)
        self.assertFalse(key.exists())

    def test_wrong_key_rejected(self):
        (self.directory / 'vault.key').write_bytes(os.urandom(32))
        with self.assertRaises(KeyStoreError):
            create_app(self.store.path, key_directory=self.directory)
