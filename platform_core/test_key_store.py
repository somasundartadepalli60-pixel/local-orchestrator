import os
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from .key_store import KeyStoreError, load_or_create_key
from .secret_vault import SecretVault


@unittest.skipUnless(os.name == 'posix', 'POSIX permissions required')
class KeyStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.path = self.directory / 'vault.key'

    def test_restart(self):
        key = load_or_create_key(self.directory, allow_create=True)
        envelope = SecretVault(key).seal(1, 'secret')
        self.assertEqual(SecretVault(load_or_create_key(self.directory)).open(1, envelope), 'secret')

    def test_missing_fails_closed(self):
        with self.assertRaises(KeyStoreError):
            load_or_create_key(self.directory)
        self.assertFalse(self.path.exists())

    def test_corrupt_key_not_replaced(self):
        self.path.write_bytes(b'broken')
        self.path.chmod(0o600)
        with self.assertRaises(KeyStoreError):
            load_or_create_key(self.directory, allow_create=True)
        self.assertEqual(self.path.read_bytes(), b'broken')

    def test_public_permissions_rejected(self):
        load_or_create_key(self.directory, allow_create=True)
        self.path.chmod(0o644)
        with self.assertRaises(KeyStoreError):
            load_or_create_key(self.directory)

    def test_symlink_rejected(self):
        other = self.directory / 'other'
        other.write_bytes(b'x' * 32)
        other.chmod(0o600)
        self.path.symlink_to(other)
        with self.assertRaises(KeyStoreError):
            load_or_create_key(self.directory)

    def test_concurrent_initialization(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            keys = list(pool.map(lambda _: load_or_create_key(self.directory, allow_create=True), range(16)))
        self.assertEqual(len(set(keys)), 1)
