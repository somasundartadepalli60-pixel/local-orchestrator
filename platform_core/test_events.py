import tempfile
import unittest
from pathlib import Path
from .store import Store
from .security import register, Invalid
from .events import record, history


class EventTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / 'events.db')
        self.store.initialize()
        with self.store.transaction() as db:
            self.first = register(db, 'first', 'first long password')
            self.second = register(db, 'second', 'second long password')

    def test_isolation_and_pagination(self):
        with self.store.transaction() as db:
            first = record(db, self.first, 'session.login')
            record(db, self.second, 'session.login')
            last = record(db, self.first, 'session.logout')
            page = history(db, self.first, limit=1)
            self.assertEqual(page['items'][0]['id'], last)
            next_page = history(db, self.first, page['next_before'], 1)
            self.assertEqual(next_page['items'][0]['id'], first)
            self.assertIsNone(next_page['next_before'])

    def test_rollback(self):
        with self.assertRaises(RuntimeError):
            with self.store.transaction() as db:
                record(db, self.first, 'session.login')
                raise RuntimeError('abort')
        with self.store.transaction() as db:
            self.assertEqual(history(db, self.first)['items'], [])

    def test_invalid_input(self):
        with self.store.transaction() as db:
            with self.assertRaises(Invalid):
                record(db, self.first, 'unknown')
            with self.assertRaises(Invalid):
                history(db, self.first, limit=101)
