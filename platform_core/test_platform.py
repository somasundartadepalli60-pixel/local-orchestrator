import tempfile
import unittest
from pathlib import Path
from platform_core.store import Store
from platform_core import security, projects

class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name)/'test.db')
        self.store.initialize()
        with self.store.transaction() as db:
            self.owner = security.register(db,'owner','long password one')
            self.reader = security.register(db,'reader','long password two')
        self.actor = dict(id=self.owner, administrator=0)
        self.other = dict(id=self.reader, administrator=0)

    def test_session_revocation(self):
        with self.store.transaction() as db:
            token = security.login(db,'OWNER','long password one',100)
            self.assertEqual(security.principal(db,token,101)['id'],self.owner)
            security.revoke(db,token)
            with self.assertRaises(security.Denied):
                security.principal(db,token,102)

    def test_expiration(self):
        with self.store.transaction() as db:
            token = security.login(db,'owner','long password one',100)
            with self.assertRaises(security.Denied):
                security.principal(db,token,3700)

    def test_throttle(self):
        with self.store.transaction() as db:
            for _ in range(5):
                self.assertIsNone(security.login(db,'owner','incorrect',100))
            self.assertIsNone(security.login(db,'owner','long password one',101))
            self.assertIsNotNone(security.login(db,'owner','long password one',401))

    def test_workspace_isolation(self):
        with self.store.transaction() as db:
            p = projects.create(db,self.actor,'Private','development')
            self.assertEqual(projects.listing(db,self.other),[])
            with self.assertRaises(security.Denied):
                projects.require(db,self.other,p['id'],'read')
            projects.grant(db,self.actor,p['id'],self.reader,'reader')
            self.assertEqual(len(projects.listing(db,self.other)),1)
            with self.assertRaises(security.Denied):
                projects.update(db,self.other,p['id'],'Changed','testing',1)

    def test_revision_conflict(self):
        with self.store.transaction() as db:
            p = projects.create(db,self.actor,'Private','development')
            projects.update(db,self.actor,p['id'],'Updated','testing',1)
            with self.assertRaises(security.Conflict):
                projects.update(db,self.actor,p['id'],'Stale','testing',1)

    def test_audit_permission_matrix(self):
        with self.store.transaction() as db:
            key = projects.create(db, self.actor, 'Audit Lab', 'testing')['id']
            for role in ('reader', 'operator', 'developer', 'auditor'):
                projects.grant(db, self.actor, key, self.reader, role)
                access = projects.effective_permissions(db, self.other, key)
                self.assertEqual('audit' in access['permissions'], role == 'auditor')
                if role == 'auditor':
                    projects.require(db, self.other, key, 'audit')
                else:
                    with self.assertRaises(security.Denied):
                        projects.require(db, self.other, key, 'audit')
            projects.remove_member(db, self.actor, key, self.reader)
            with self.assertRaises(security.Denied):
                projects.effective_permissions(db, self.other, key)

    def test_owner_and_admin_audit_permissions(self):
        with self.store.transaction() as db:
            key = projects.create(db, self.actor, 'Admin Lab', 'testing')['id']
            for actor in (self.actor, dict(self.other, administrator=1)):
                self.assertIn('audit', projects.effective_permissions(db, actor, key)['permissions'])
                projects.require(db, actor, key, 'audit')
