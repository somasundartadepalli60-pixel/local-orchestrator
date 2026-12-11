"""Authenticated encryption for local account secrets with caller-managed keys."""
import base64
import binascii
import secrets
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class SecretVault:
    VERSION = b'\x01'

    def __init__(self, key: bytes):
        if not isinstance(key, bytes) or len(key) != 32:
            raise ValueError('A 256-bit vault key is required')
        self._cipher = AESGCM(key)

    @staticmethod
    def generate_key():
        return AESGCM.generate_key(bit_length=256)

    @staticmethod
    def _context(account_id):
        if not isinstance(account_id, int) or isinstance(account_id, bool) or account_id <= 0:
            raise ValueError('Invalid account identifier')
        return f'orchestrator:totp:v1:{account_id}'.encode('ascii')

    def seal(self, account_id, secret):
        context = self._context(account_id)
        if not isinstance(secret, str) or not secret or len(secret) > 256:
            raise ValueError('Invalid secret')
        nonce = secrets.token_bytes(12)
        ciphertext = self._cipher.encrypt(nonce, secret.encode('ascii'), context)
        return base64.urlsafe_b64encode(self.VERSION + nonce + ciphertext).decode('ascii')

    def open(self, account_id, envelope):
        context = self._context(account_id)
        if not isinstance(envelope, str) or len(envelope) > 512:
            raise ValueError('Invalid secret envelope')
        try:
            raw = base64.b64decode(envelope, altchars=b'-_', validate=True)
            if len(raw) < 30 or raw[:1] != self.VERSION:
                raise ValueError('Invalid secret envelope')
            return self._cipher.decrypt(raw[1:13], raw[13:], context).decode('ascii')
        except (InvalidTag, binascii.Error, UnicodeError):
            raise ValueError('Invalid secret envelope') from None
