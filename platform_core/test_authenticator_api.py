import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from .api import create_app
from .store import Store
from .security import register
from .secret_vault import SecretVault
from .totp import code_at


class AuthenticatorApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'api.db'
        origin = 'http://127.0.0.1:8000'
        self.client = TestClient(create_app(path, vault=SecretVault(SecretVault.generate_key())), base_url=origin, headers={'Origin': origin})
        with Store(path).transaction() as db:
            register(db, 'alice', 'long test password')
        self.credentials = {'username': 'alice', 'password': 'long test password'}

    def enroll(self):
        return self.client.post('/api/me/authenticator/enroll', json={'password': self.credentials['password']})

    def test_enrollment(self):
        self.assertEqual(self.enroll().status_code, 403)
        self.assertEqual(self.client.post('/api/login', json=self.credentials).status_code, 200)
        secret = self.enroll().json()['secret']
        otp = code_at(secret, int(time.time()) // 30)
        self.assertEqual(self.client.post('/api/me/authenticator/confirm', json={'otp': otp}).status_code, 200)
        self.assertTrue(self.client.get('/api/me/authenticator').json()['enabled'])
        self.assertEqual(self.enroll().status_code, 409)
        self.client.post('/api/logout')
        self.assertEqual(self.client.post('/api/login', json=self.credentials).status_code, 401)

    def test_failed_confirmation_invalidates_pending(self):
        self.client.post('/api/login', json=self.credentials)
        secret = self.enroll().json()['secret']
        self.assertEqual(self.client.post('/api/me/authenticator/confirm', json={'otp': 'xxxxxx'}).status_code, 403)
        otp = code_at(secret, int(time.time()) // 30)
        self.assertEqual(self.client.post('/api/me/authenticator/confirm', json={'otp': otp}).status_code, 403)

    def test_disable_requires_fresh_otp_and_revokes_session(self):
        from unittest.mock import patch
        with patch('time.time', return_value=1800000000):
            self.client.post('/api/login', json=self.credentials)
            secret = self.enroll().json()['secret']
            otp = code_at(secret, 1800000000 // 30)
            self.client.post('/api/me/authenticator/confirm', json={'otp': otp})
            body = {'password': self.credentials['password'], 'otp': otp}
            self.assertEqual(self.client.post('/api/me/authenticator/disable', json=body).status_code, 403)
        with patch('time.time', return_value=1800000030):
            body['otp'] = code_at(secret, 1800000030 // 30)
            self.assertEqual(self.client.post('/api/me/authenticator/disable', json=body).status_code, 200)
            self.assertEqual(self.client.get('/api/me').status_code, 403)
            self.assertEqual(self.client.post('/api/login', json=self.credentials).status_code, 200)
            self.assertFalse(self.client.get('/api/me/authenticator').json()['enabled'])

    def test_disable_requires_session(self):
        self.assertEqual(self.client.post('/api/me/authenticator/disable', json={'password': 'long test password', 'otp': '123456'}).status_code, 403)

    def test_offline_recovery_restores_access_after_authenticator_loss(self):
        self.client.post('/api/login', json=self.credentials)
        codes = self.client.post('/api/account/recovery-codes', json={'password': self.credentials['password']}).json()['codes']
        secret = self.enroll().json()['secret']
        otp = code_at(secret, int(time.time()) // 30)
        self.assertEqual(self.client.post('/api/me/authenticator/confirm', json={'otp': otp}).status_code, 200)
        body = {'username': 'alice', 'code': '0' * 40, 'new_password': 'replacement password'}
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 403)
        self.assertTrue(self.client.get('/api/me/authenticator').json()['enabled'])
        body['code'] = codes[0]
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 200)
        self.assertEqual(self.client.get('/api/me').status_code, 403)
        self.assertEqual(self.client.post('/api/login', json=self.credentials).status_code, 401)
        self.assertEqual(self.client.post('/api/login', json={'username': 'alice', 'password': body['new_password']}).status_code, 200)
        self.assertFalse(self.client.get('/api/me/authenticator').json()['enabled'])
        body['code'] = codes[1]
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 403)

    def test_enrollment_budget_counts_bad_passwords_and_expires(self):
        from unittest.mock import patch
        with patch('time.time', return_value=1800000000):
            self.client.post('/api/login', json=self.credentials)
            for _ in range(4):
                self.assertEqual(self.client.post('/api/me/authenticator/enroll', json={'password': 'wrong'}).status_code, 403)
            self.assertEqual(self.enroll().status_code, 200)
            blocked = self.enroll()
            self.assertEqual(blocked.status_code, 429)
            self.assertEqual(blocked.headers['Retry-After'], '300')
        with patch('time.time', return_value=1800000300):
            self.assertEqual(self.enroll().status_code, 200)
