import unittest
from . import test_api


class RecoveryInventoryTests(unittest.TestCase):
    setUp = test_api.ApiTests.setUp
    login = test_api.ApiTests.login

    def test_inventory_and_revocation(self):
        url = '/api/account/recovery-codes'
        self.assertEqual(self.client.get(url).status_code, 403)
        self.login()
        self.assertEqual(self.client.get(url).json(), {'configured': False, 'remaining': 0})
        code = self.client.post(url, json={'password':'long admin password'}).json()['codes'][0]
        self.assertEqual(self.client.get(url).json(), {'configured': True, 'remaining': 8})
        self.assertEqual(self.client.post(url+'/revoke', json={'password':'wrong'}).status_code, 403)
        self.assertEqual(self.client.get(url).json()['remaining'], 8)
        self.assertEqual(self.client.post(url+'/revoke', json={'password':'long admin password'}).json(), {'revoked':8})
        self.assertEqual(self.client.get(url).json()['remaining'], 0)
        self.assertEqual(self.client.post('/api/recovery/reset', json={'username':'admin','code':code,'new_password':'replacement password'}).status_code, 403)

    def test_revocation_requires_session(self):
        self.assertEqual(self.client.post('/api/account/recovery-codes/revoke', json={'password':'long admin password'}).status_code, 403)
