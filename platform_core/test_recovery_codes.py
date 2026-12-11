import unittest
from . import test_api


class RecoveryTests(unittest.TestCase):
    setUp = test_api.ApiTests.setUp
    login = test_api.ApiTests.login
    def test_recovery_lifecycle(self):
        self.login()
        result = self.client.post('/api/account/recovery-codes', json={'password': 'long admin password'})
        self.assertEqual(result.status_code, 200)
        codes = result.json()['codes']
        self.assertEqual(len(set(codes)), 8)
        self.assertEqual(result.headers['cache-control'], 'no-store')
        body = {'username': 'admin', 'code': codes[0], 'new_password': 'replacement password'}
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 200)
        self.assertEqual(self.client.get('/api/me').status_code, 403)
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 403)
        body['code'] = codes[1]
        self.assertEqual(self.client.post('/api/recovery/reset', json=body).status_code, 403)
        self.assertEqual(self.login().status_code, 401)
        self.assertEqual(self.client.post('/api/login', json={'username':'admin','password':'replacement password'}).status_code, 200)

    def test_recovery_requires_password(self):
        self.login()
        self.assertEqual(self.client.post('/api/account/recovery-codes', json={'password':'wrong'}).status_code, 403)

    def test_reissue_invalidates_previous_codes(self):
        self.login()
        endpoint = '/api/account/recovery-codes'
        first = self.client.post(endpoint, json={'password':'long admin password'}).json()['codes']
        self.client.post(endpoint, json={'password':'long admin password'})
        self.assertEqual(self.client.post('/api/recovery/reset', json={'username':'admin','code':first[0],'new_password':'replacement password'}).status_code, 403)
