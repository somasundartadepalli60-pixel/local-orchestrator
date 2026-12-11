import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from .api import create_app
from .store import Store
from .security import register


class ApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'api.db'
        self.origin = 'http://127.0.0.1:8000'
        self.client = TestClient(create_app(path), base_url=self.origin,
                                 headers={'Origin': self.origin})
        with Store(path).transaction() as db:
            register(db, 'admin', 'long admin password', administrator=True)

    def login(self):
        return self.client.post('/api/login', json={'username':'admin','password':'long admin password'})

    def test_authentication(self):
        self.assertEqual(self.client.get('/api/me').status_code, 403)
        result = self.login()
        self.assertEqual(result.status_code, 200)
        self.assertIn('HttpOnly', result.headers['set-cookie'])
        self.assertEqual(self.client.get('/api/me').json()['username'], 'admin')
        self.assertEqual(self.client.post('/api/logout').status_code, 200)
        self.assertEqual(self.client.get('/api/me').status_code, 403)

    def test_origin_and_host(self):
        self.assertEqual(self.client.post('/api/login', headers={'Origin':'http://evil.test'}).status_code, 403)
        self.assertEqual(self.client.get('/api/me', headers={'Host':'evil.test'}).status_code, 403)

    def test_workspace_revision(self):
        self.login()
        result = self.client.post('/api/projects', json={'name':'Lab','environment':'testing'})
        self.assertEqual(result.status_code, 201)
        key = result.json()['id']
        body = {'name':'Lab 2','environment':'testing','revision':1}
        self.assertEqual(self.client.put(f'/api/projects/{key}', json=body).status_code, 200)
        self.assertEqual(self.client.put(f'/api/projects/{key}', json=body).status_code, 409)

    def test_session_inventory_and_revocation(self):
        self.login()
        first = self.client.cookies.get('platform_session')
        self.login()
        second = self.client.cookies.get('platform_session')
        sessions = self.client.get('/api/sessions').json()
        self.assertEqual(len(sessions), 2)
        current = next(s for s in sessions if s['current'])
        other = next(s for s in sessions if not s['current'])
        self.assertEqual(self.client.delete('/api/sessions/' + current['id']).status_code, 403)
        self.assertEqual(self.client.delete('/api/sessions/' + other['id']).status_code, 200)
        self.client.cookies.set('platform_session', first, domain='127.0.0.1', path='/')
        self.assertEqual(self.client.get('/api/me').status_code, 403)
        self.client.cookies.set('platform_session', second, domain='127.0.0.1', path='/')
        self.assertEqual(self.client.get('/api/me').status_code, 200)

    def test_revoke_all_other_sessions(self):
        self.login()
        self.login()
        self.assertEqual(self.client.delete('/api/sessions').json(), {'revoked': 1})
        self.assertEqual(len(self.client.get('/api/sessions').json()), 1)

    def test_password_rotation(self):
        self.login()
        self.login()
        body = {'current_password':'long admin password','new_password':'new strong password'}
        result = self.client.post('/api/account/password', json=body)
        self.assertEqual(result.json(), {'changed':True,'revoked_sessions':1})
        self.assertEqual(len(self.client.get('/api/sessions').json()), 1)
        self.assertEqual(self.login().status_code, 401)
        self.assertEqual(self.client.post('/api/login', json={'username':'admin','password':'new strong password'}).status_code, 200)

    def test_password_rotation_rejects_wrong_password(self):
        self.login()
        result = self.client.post('/api/account/password', json={'current_password':'incorrect','new_password':'new strong password'})
        self.assertEqual(result.status_code, 403)
        self.assertEqual(self.login().status_code, 200)

    def test_membership_revocation(self):
        self.login()
        account = self.client.post('/api/accounts', json={
            'username': 'reader', 'password': 'long reader password'}).json()['id']
        key = self.client.post('/api/projects', json={
            'name': 'Private Lab', 'environment': 'testing'}).json()['id']
        url = f'/api/projects/{key}/members'
        self.assertEqual(self.client.put(url, json={'account_id': account, 'role': 'reader'}).status_code, 200)
        self.assertEqual(len(self.client.get(url).json()), 2)
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin': self.origin}) as reader:
            reader.post('/api/login', json={'username': 'reader', 'password': 'long reader password'})
            self.assertEqual(len(reader.get('/api/projects').json()), 1)
            self.assertEqual(reader.get(url).status_code, 403)
            self.assertEqual(reader.delete(f'{url}/{account}').status_code, 403)
            self.assertEqual(self.client.delete(f'{url}/{account}').status_code, 200)
            self.assertEqual(reader.get('/api/projects').json(), [])
        self.assertEqual(self.client.delete(f'{url}/{account}').status_code, 404)

    def test_owner_cannot_be_removed(self):
        self.login()
        owner = self.client.get('/api/me').json()['id']
        key = self.client.post('/api/projects', json={
            'name': 'Owned Lab', 'environment': 'development'}).json()['id']
        self.assertEqual(self.client.delete(f'/api/projects/{key}/members/{owner}').status_code, 422)

    def test_template_round_trip(self):
        self.login()
        original = self.client.post('/api/projects', json={'name':'Source Lab','environment':'testing'}).json()
        template = self.client.get(f"/api/projects/{original['id']}/template").json()
        self.assertEqual(template, {'version':1,'name':'Source Lab','environment':'testing'})
        result = self.client.post('/api/project-templates/import', json={'template':template,'name':'Copy Lab'})
        self.assertEqual(result.status_code, 201)
        self.assertNotEqual(result.json()['id'], original['id'])
        self.assertEqual(result.json()['environment'], 'testing')
        self.assertEqual(self.client.post('/api/project-templates/import', json={'template':template}).status_code, 409)

    def test_template_rejects_privilege_fields(self):
        self.login()
        template = {'version':1,'name':'Injected','environment':'testing','owner':999}
        self.assertEqual(self.client.post('/api/project-templates/import', json={'template':template}).status_code, 422)
        self.assertEqual(self.client.get('/api/projects').json(), [])
        del template['owner']
        template['version'] = True
        self.assertEqual(self.client.post('/api/project-templates/import', json={'template':template}).status_code, 422)

    def test_template_requires_authentication(self):
        self.assertEqual(self.client.get('/api/projects/1/template').status_code, 403)
        self.assertEqual(self.client.post('/api/project-templates/import', json={'template':{}}).status_code, 403)

    def test_workspace_delete_confirmation_and_revision(self):
        self.login()
        project = self.client.post('/api/projects', json={'name':'Delete Lab','environment':'testing'}).json()
        url = f"/api/projects/{project['id']}/delete"
        self.assertEqual(self.client.post(url, json={'revision':1,'confirmation':'Wrong'}).status_code, 422)
        self.assertEqual(self.client.post(url, json={'revision':2,'confirmation':'Delete Lab'}).status_code, 409)
        self.assertEqual(self.client.post(url, json={'revision':1,'confirmation':'Delete Lab'}).status_code, 200)
        self.assertEqual(self.client.get('/api/projects').json(), [])
        activity = self.client.get('/api/account/activity').json()['items']
        self.assertEqual(activity[0]['kind'], 'workspace.deleted')

    def test_workspace_delete_denies_operator(self):
        self.login()
        account = self.client.post('/api/accounts', json={'username':'operator','password':'long operator password'}).json()['id']
        project = self.client.post('/api/projects', json={'name':'Protected Lab','environment':'testing'}).json()
        key = project['id']
        self.assertEqual(self.client.put(f'/api/projects/{key}/members', json={'account_id':account,'role':'operator'}).status_code, 200)
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin':self.origin}) as operator:
            operator.post('/api/login', json={'username':'operator','password':'long operator password'})
            self.assertEqual(operator.post(f'/api/projects/{key}/delete', json={'revision':1,'confirmation':'Protected Lab'}).status_code, 403)
        self.assertEqual(len(self.client.get('/api/projects').json()), 1)

    def test_effective_permissions_follow_membership(self):
        self.login()
        account = self.client.post('/api/accounts', json={
            'username': 'viewer', 'password': 'long viewer password'}).json()['id']
        key = self.client.post('/api/projects', json={
            'name': 'Permission Lab', 'environment': 'testing'}).json()['id']
        url = f'/api/projects/{key}/permissions'
        self.assertEqual(self.client.get(url).json()['role'], 'owner')
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin': self.origin}) as viewer:
            viewer.post('/api/login', json={'username': 'viewer', 'password': 'long viewer password'})
            self.assertEqual(viewer.get(url).status_code, 403)
            for role, expected in [('reader', ['read']), ('operator', ['edit', 'read'])]:
                self.client.put(f'/api/projects/{key}/members', json={'account_id': account, 'role': role})
                self.assertEqual(viewer.get(url).json(), {'project_id': key, 'role': role, 'permissions': expected})
            self.client.delete(f'/api/projects/{key}/members/{account}')
            self.assertEqual(viewer.get(url).status_code, 403)

    def test_account_directory_pagination_and_privacy(self):
        self.login()
        for username in ('alpha-one', 'alpha-two', 'beta'):
            self.client.post('/api/accounts', json={'username': username, 'password': 'long test password'})
        first = self.client.get('/api/accounts', params={'prefix': 'ALPHA', 'limit': 1}).json()
        self.assertEqual(first['items'][0]['username'], 'alpha-one')
        self.assertEqual(set(first['items'][0]), {'id', 'username', 'enabled', 'administrator'})
        second = self.client.get('/api/accounts', params={'prefix': 'alpha', 'after': first['next_after']}).json()
        self.assertEqual([x['username'] for x in second['items']], ['alpha-two'])
        self.assertIsNone(second['next_after'])
        self.assertEqual(self.client.get('/api/accounts?limit=101').status_code, 422)

    def test_account_directory_requires_admin(self):
        self.assertEqual(self.client.get('/api/accounts').status_code, 403)
        self.login()
        self.client.post('/api/accounts', json={'username': 'reader', 'password': 'long reader password'})
        self.client.post('/api/login', json={'username': 'reader', 'password': 'long reader password'})
        self.assertEqual(self.client.get('/api/accounts').status_code, 403)

    def test_account_suspension_revokes_sessions(self):
        self.login()
        key = self.client.post('/api/accounts', json={'username':'suspended','password':'long test password'}).json()['id']
        url = f'/api/accounts/{key}/status'
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin':self.origin}) as member:
            credentials = {'username':'suspended','password':'long test password'}
            self.assertEqual(member.post('/api/login', json=credentials).status_code, 200)
            self.assertEqual(member.put(url, json={'enabled':False}).status_code, 403)
            result = self.client.put(url, json={'enabled':False}).json()
            self.assertEqual(result['revoked_sessions'], 1)
            self.assertEqual(member.get('/api/me').status_code, 403)
            self.assertEqual(member.post('/api/login', json=credentials).status_code, 401)
            self.assertFalse(self.client.put(url, json={'enabled':False}).json()['changed'])
            self.assertEqual(self.client.put(url, json={'enabled':True}).status_code, 200)
            self.assertEqual(member.get('/api/me').status_code, 403)
            self.assertEqual(member.post('/api/login', json=credentials).status_code, 200)

    def test_account_status_rejects_self_and_invalid_input(self):
        self.login()
        key = self.client.get('/api/me').json()['id']
        self.assertEqual(self.client.put(f'/api/accounts/{key}/status', json={'enabled':False}).status_code, 422)
        self.assertEqual(self.client.put('/api/accounts/99999/status', json={'enabled':False}).status_code, 422)
        self.assertEqual(self.client.put('/api/accounts/99999/status', json={'enabled':'false'}).status_code, 422)

    def test_administrator_delegation_revokes_sessions(self):
        self.login()
        credentials = {'username': 'delegate', 'password': 'long delegate password'}
        key = self.client.post('/api/accounts', json=credentials).json()['id']
        url = f'/api/accounts/{key}/administrator'
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin': self.origin}) as member:
            member.post('/api/login', json=credentials)
            self.assertEqual(member.put(url, json={'administrator': True}).status_code, 403)
            self.assertEqual(self.client.put(url, json={'administrator': True}).json()['revoked_sessions'], 1)
            self.assertEqual(member.get('/api/me').status_code, 403)
            member.post('/api/login', json=credentials)
            self.assertEqual(member.get('/api/accounts').status_code, 200)
            self.assertEqual(self.client.put(url, json={'administrator': False}).json()['revoked_sessions'], 1)
            member.post('/api/login', json=credentials)
            self.assertEqual(member.get('/api/accounts').status_code, 403)
        self.assertEqual(self.client.get('/api/account/activity').json()['items'][0]['kind'], 'account.role_changed')

    def test_administrator_delegation_validation(self):
        self.login()
        own = self.client.get('/api/me').json()['id']
        self.assertEqual(self.client.put(f'/api/accounts/{own}/administrator', json={'administrator': False}).status_code, 422)
        key = self.client.post('/api/accounts', json={'username': 'disabled', 'password': 'long test password'}).json()['id']
        url = f'/api/accounts/{key}/administrator'
        self.assertFalse(self.client.put(url, json={'administrator': False}).json()['changed'])
        self.assertEqual(self.client.put(url, json={'administrator': 'true'}).status_code, 422)
        self.client.put(f'/api/accounts/{key}/status', json={'enabled': False})
        self.assertEqual(self.client.put(url, json={'administrator': True}).status_code, 422)

    def test_workspace_ownership_transfer(self):
        self.login()
        credentials = {'username': 'successor', 'password': 'long successor password'}
        recipient = self.client.post('/api/accounts', json=credentials).json()['id']
        project = self.client.post('/api/projects', json={'name':'Transfer Lab','environment':'testing'}).json()
        key = project['id']
        url = f'/api/projects/{key}/transfer'
        body = {'recipient':recipient,'revision':1,'confirmation':'Transfer Lab'}
        self.assertEqual(self.client.post(url, json=body).status_code, 422)
        self.client.put(f'/api/projects/{key}/members', json={'account_id':recipient,'role':'operator'})
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin':self.origin}) as member:
            member.post('/api/login', json=credentials)
            self.assertEqual(member.post(url, json=body).status_code, 403)
            self.assertEqual(self.client.post(url, json=dict(body, revision=2)).status_code, 409)
            self.assertEqual(self.client.post(url, json=dict(body, confirmation='Wrong')).status_code, 422)
            result = self.client.post(url, json=body)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()['owner'], recipient)
            self.assertEqual(result.json()['revision'], 2)
            self.assertEqual(member.get(f'/api/projects/{key}/permissions').json()['role'], 'owner')
            self.assertEqual(member.get('/api/account/activity').json()['items'][0]['kind'], 'workspace.transferred')
            members = member.get(f'/api/projects/{key}/members').json()
            self.assertEqual([m['role'] for m in members], ['owner','reader'])

    def test_validation_does_not_echo_credentials(self):
        secret = 'private-password-' * 20
        result = self.client.post('/api/login', json={'username': 'admin', 'password': secret})
        self.assertEqual(result.status_code, 422)
        self.assertNotIn(secret, result.text)
        self.assertEqual(result.json()['issues'][0]['location'], ['body', 'password'])

    def test_invalid_json_does_not_echo_body(self):
        result = self.client.post('/api/login', content='{"password":"secret-value"',
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(result.status_code, 422)
        self.assertNotIn('secret-value', result.text)

    def test_workspace_activity_http_access_and_revocation(self):
        self.login()
        credentials = {'username': 'journaluser', 'password': 'long journal password'}
        account = self.client.post('/api/accounts', json=credentials).json()['id']
        key = self.client.post('/api/projects', json={'name': 'Journal Lab', 'environment': 'testing'}).json()['id']
        url = f'/api/projects/{key}/activity'
        members = f'/api/projects/{key}/members'
        with TestClient(self.client.app, base_url=self.origin, headers={'Origin': self.origin}) as viewer:
            self.assertEqual(viewer.get(url).status_code, 403)
            self.assertEqual(viewer.post('/api/login', json=credentials).status_code, 200)
            self.assertEqual(viewer.get(url).status_code, 403)
            for role in ('reader', 'operator', 'developer'):
                self.assertEqual(self.client.put(members, json={'account_id': account, 'role': role}).status_code, 200)
                self.assertEqual(viewer.get(url).status_code, 403)
            self.assertEqual(self.client.put(members, json={'account_id': account, 'role': 'auditor'}).status_code, 200)
            result = viewer.get(url, params={'limit': 1})
            self.assertEqual(result.status_code, 200)
            page = result.json()
            self.assertEqual(page['items'][0]['kind'], 'workspace.member_granted')
            self.assertIsNotNone(page['next_before'])
            next_page = viewer.get(url, params={'before': page['next_before']}).json()
            self.assertTrue(all(item['id'] < page['next_before'] for item in next_page['items']))
            self.assertEqual(viewer.get(url, params={'limit': 101}).status_code, 422)
            self.assertEqual(viewer.get(url, params={'before': 0}).status_code, 422)
            self.assertEqual(self.client.delete(f'{members}/{account}').status_code, 200)
            self.assertEqual(viewer.get(url).status_code, 403)

    def test_workspace_activity_http_deleted_and_recreated(self):
        self.login()
        body = {'name': 'Recreated Lab', 'environment': 'testing'}
        old = self.client.post('/api/projects', json=body).json()['id']
        self.assertEqual(self.client.post(f'/api/projects/{old}/delete', json={'revision': 1, 'confirmation': body['name']}).status_code, 200)
        new = self.client.post('/api/projects', json=body).json()['id']
        self.assertNotEqual(old, new)
        self.assertEqual(self.client.get(f'/api/projects/{old}/activity').status_code, 403)
        result = self.client.get(f'/api/projects/{new}/activity')
        self.assertEqual(result.status_code, 200)
        self.assertEqual([item['kind'] for item in result.json()['items']], ['workspace.created'])

    def test_workspace_activity_http_filter_and_cursor(self):
        self.login()
        account = self.client.post('/api/accounts', json={'username': 'filteruser', 'password': 'long filter password'}).json()['id']
        key = self.client.post('/api/projects', json={'name': 'Filter Lab', 'environment': 'testing'}).json()['id']
        url = f'/api/projects/{key}/activity'
        members = f'/api/projects/{key}/members'
        for role in ('reader', 'auditor'):
            self.assertEqual(self.client.put(members, json={'account_id': account, 'role': role}).status_code, 200)
        params = {'kind': 'workspace.member_granted', 'limit': 1}
        response = self.client.get(url, params=params)
        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(len(page['items']), 1)
        self.assertEqual(page['items'][0]['kind'], params['kind'])
        self.assertIsNotNone(page['next_before'])
        second = self.client.get(url, params=dict(params, before=page['next_before'])).json()
        self.assertEqual(len(second['items']), 1)
        self.assertLess(second['items'][0]['id'], page['items'][0]['id'])
        self.assertEqual(second['items'][0]['kind'], params['kind'])
        self.assertIsNone(second['next_before'])
        for kind in ('session.login', 'workspace.unknown', ''):
            self.assertEqual(self.client.get(url, params={'kind': kind}).status_code, 422)
        self.assertEqual(self.client.get(url, params={'kind': 'workspace.deleted'}).json(), {'items': [], 'next_before': None})
