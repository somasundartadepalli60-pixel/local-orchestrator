from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from platform_core.store import Store, SCHEMA, SCHEMA_VERSION, SchemaVersionError


class MigrationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / 'platform.db')

    def test_fresh_database_and_repeated_initialization(self):
        self.store.initialize()
        self.store.initialize()
        with self.store.transaction() as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
            indexes = {row['name'] for row in db.execute('PRAGMA index_list(memberships)')}
            self.assertIn('memberships_account', indexes)

    def test_legacy_data_preserved(self):
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.executescript(SCHEMA)
            db.execute("INSERT INTO accounts(username, verifier) VALUES ('legacy', 'example')")
        self.store.initialize()
        with self.store.transaction() as db:
            self.assertEqual(db.execute('SELECT username FROM accounts').fetchone()[0], 'legacy')

    def test_future_version_rejected(self):
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute('PRAGMA user_version=99')
        with self.assertRaises(SchemaVersionError):
            self.store.initialize()
        with closing(sqlite3.connect(self.store.path)) as db, db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 99)

    def test_failed_migration_rolls_back(self):
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute('CREATE TABLE accounts(unexpected INTEGER)')
            db.execute('CREATE TABLE projects(unexpected INTEGER)')
        with self.assertRaises(sqlite3.OperationalError):
            self.store.initialize()
        with closing(sqlite3.connect(self.store.path)) as db, db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 0)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='memberships'").fetchone())
