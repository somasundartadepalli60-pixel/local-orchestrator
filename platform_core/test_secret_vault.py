import unittest
import base64
from platform_core.secret_vault import SecretVault
from platform_core.totp import new_secret


class SecretVaultTests(unittest.TestCase):
    def setUp(self):
        self.vault = SecretVault(SecretVault.generate_key())
        self.secret = new_secret()

    def test_roundtrip_and_random_nonce(self):
        first = self.vault.seal(1, self.secret)
        second = self.vault.seal(1, self.secret)
        self.assertNotEqual(first, second)
        self.assertEqual(self.vault.open(1, first), self.secret)
        self.assertEqual(self.vault.open(1, second), self.secret)

    def test_account_binding(self):
        envelope = self.vault.seal(1, self.secret)
        with self.assertRaises(ValueError):
            self.vault.open(2, envelope)

    def test_tampering(self):
        raw = bytearray(base64.urlsafe_b64decode(self.vault.seal(1, self.secret)))
        raw[-1] ^= 1
        with self.assertRaises(ValueError):
            self.vault.open(1, base64.urlsafe_b64encode(raw).decode())

    def test_wrong_key(self):
        other = SecretVault(SecretVault.generate_key())
        with self.assertRaises(ValueError):
            other.open(1, self.vault.seal(1, self.secret))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            SecretVault(b'short')
        with self.assertRaises(ValueError):
            self.vault.seal(0, self.secret)
        with self.assertRaises(ValueError):
            self.vault.open(1, 'not an envelope')
