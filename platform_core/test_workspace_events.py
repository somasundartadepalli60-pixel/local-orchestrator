import tempfile
import unittest
from pathlib import Path
from .store import Store
from .security import register, Denied, Conflict
from . import projects, events


class WorkspaceEventsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / 'workspace.db')
        self.store.initialize()
        with self.store.transaction() as db:
            self.owner = {'id': register(db, 'owner', 'owner long password'), 'administrator': False}
            self.other = {'id': register(db, 'other', 'other long password'), 'administrator': False}
            self.key = projects.create(db, self.owner, 'Demo', 'development')['id']

    def test_mutations_record_actor_and_target(self):
        with self.store.transaction() as db:
            projects.update(db, self.owner, self.key, 'Renamed', 'testing', 1)
            projects.grant(db, self.owner, self.key, self.other['id'], 'reader')
            self.assertTrue(projects.remove_member(db, self.owner, self.key, self.other['id']))
            self.assertFalse(projects.remove_member(db, self.owner, self.key, self.other['id']))
            items = events.history(db, self.owner['id'])['items']
            self.assertEqual([item['kind'] for item in items], ['workspace.member_removed', 'workspace.member_granted', 'workspace.updated', 'workspace.created'])
            self.assertEqual(items[0]['details']['account_id'], self.other['id'])
            self.assertEqual(items[2]['details']['revision'], 2)
            self.assertEqual(events.history(db, self.other['id'])['items'], [])

    def test_denied_and_stale_mutations_not_recorded(self):
        with self.store.transaction() as db:
            with self.assertRaises(Denied):
                projects.update(db, self.other, self.key, 'Bad', 'testing', 1)
            with self.assertRaises(Conflict):
                projects.update(db, self.owner, self.key, 'Bad', 'testing', 99)
            self.assertEqual(len(events.history(db, self.owner['id'])['items']), 1)

    def test_rollback_removes_event_and_change(self):
        with self.assertRaises(RuntimeError):
            with self.store.transaction() as db:
                projects.grant(db, self.owner, self.key, self.other['id'], 'reader')
                raise RuntimeError('abort')
        with self.store.transaction() as db:
            self.assertEqual(len(events.history(db, self.owner['id'])['items']), 1)
            with self.assertRaises(Denied):
                projects.require(db, self.other, self.key, 'read')

    def test_workspace_history_isolation_and_pagination(self):
        from .workspace_history import history
        with self.store.transaction() as db:
            projects.create(db, self.owner, 'Separate', 'testing')
            projects.grant(db, self.owner, self.key, self.other['id'], 'auditor')
            events.record(db, self.owner['id'], 'session.login')
            first = history(db, self.other, self.key, limit=1)
            self.assertEqual(first['items'][0]['kind'], 'workspace.member_granted')
            second = history(db, self.other, self.key, before=first['next_before'])
            self.assertEqual([item['kind'] for item in second['items']], ['workspace.created'])
            self.assertIsNone(second['next_before'])

    def test_workspace_history_denies_reader_and_outsider(self):
        from .workspace_history import history
        with self.store.transaction() as db:
            with self.assertRaises(Denied):
                history(db, self.other, self.key)
            projects.grant(db, self.owner, self.key, self.other['id'], 'reader')
            with self.assertRaises(Denied):
                history(db, self.other, self.key)

    def test_deleted_workspace_id_never_reused(self):
        from .workspace_history import history
        with self.store.transaction() as db:
            projects.delete(db, self.owner, self.key, 1, 'Demo')
        self.store.initialize()
        with self.store.transaction() as db:
            new = projects.create(db, self.other, 'New workspace', 'testing')['id']
            self.assertGreater(new, self.key)
            items = history(db, self.other, new)['items']
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]['account_id'], self.other['id'])

    def test_sequence_migration_reserves_historical_ids(self):
        with self.store.transaction() as db:
            events.record(db, self.owner['id'], 'workspace.deleted', {'workspace_id': 500})
            db.execute('DROP TABLE workspace_sequence')
            db.execute('PRAGMA user_version=7')
        self.store.initialize()
        with self.store.transaction() as db:
            new = projects.create(db, self.other, 'New workspace', 'testing')['id']
            self.assertEqual(new, 501)

    def test_deletion_records_once_and_rejects_stale_revision(self):
        with self.store.transaction() as db:
            with self.assertRaises(Conflict):
                projects.delete(db, self.owner, self.key, 99, 'Demo')
            self.assertEqual(len(events.history(db, self.owner['id'])['items']), 1)
            projects.delete(db, self.owner, self.key, 1, 'Demo')
            items = events.history(db, self.owner['id'])['items']
            self.assertEqual([item['kind'] for item in items], ['workspace.deleted', 'workspace.created'])
            self.assertEqual(items[0]['details'], {'workspace_id': self.key, 'revision': 1})

    def test_deletion_rollback_preserves_workspace(self):
        with self.assertRaises(RuntimeError):
            with self.store.transaction() as db:
                projects.delete(db, self.owner, self.key, 1, 'Demo')
                raise RuntimeError('abort deletion')
        with self.store.transaction() as db:
            self.assertEqual(projects.require(db, self.owner, self.key, 'read')['name'], 'Demo')
            self.assertEqual(len(events.history(db, self.owner['id'])['items']), 1)

    def test_activity_type_filter_paginates_matching_events(self):
        from .workspace_history import history
        with self.store.transaction() as db:
            projects.update(db, self.owner, self.key, 'First', 'testing', 1)
            projects.grant(db, self.owner, self.key, self.other['id'], 'auditor')
            projects.update(db, self.owner, self.key, 'Second', 'testing', 2)
            first = history(db, self.other, self.key, limit=1, kind='workspace.updated')
            self.assertEqual(first['items'][0]['details']['revision'], 3)
            second = history(db, self.other, self.key, before=first['next_before'], kind='workspace.updated')
            self.assertEqual([item['details']['revision'] for item in second['items']], [2])
            self.assertIsNone(second['next_before'])

    def test_activity_filter_validation_and_authorization(self):
        from .workspace_history import history
        from .security import Invalid
        with self.store.transaction() as db:
            for kind in ('session.login', 'workspace.unknown', ''):
                with self.assertRaises(Invalid):
                    history(db, self.owner, self.key, kind=kind)
            with self.assertRaises(Denied):
                history(db, self.other, self.key, kind='workspace.created')
            self.assertEqual(history(db, self.owner, self.key, kind='workspace.deleted')['items'], [])
