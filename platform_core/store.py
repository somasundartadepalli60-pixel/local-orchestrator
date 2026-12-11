"""Transactional storage for the new platform API."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS accounts (
 id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
 verifier TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
 administrator INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS account_sessions (
 digest TEXT PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
 expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
 owner INTEGER NOT NULL REFERENCES accounts(id),
 environment TEXT NOT NULL CHECK(environment IN ('development','testing','production')),
 revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS memberships (
 project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
 role TEXT NOT NULL CHECK(role IN ('operator','developer','auditor','reader')),
 PRIMARY KEY(project_id,account_id)
);
CREATE TABLE IF NOT EXISTS login_limits (
 username TEXT PRIMARY KEY, failures INTEGER NOT NULL, until INTEGER NOT NULL
);
'''

class SchemaVersionError(RuntimeError):
    """The database was created by an incompatible platform version."""


SCHEMA_VERSION = 8


def migrate(db):
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version > SCHEMA_VERSION:
        raise SchemaVersionError(f'Unsupported schema version {version}')
    if version == 0:
        # Execute individually: executescript implicitly commits pending transactions.
        for statement in SCHEMA.split(';'):
            if statement.strip():
                db.execute(statement)
        db.execute('PRAGMA user_version=1')
        version = 1
    if version == 1:
        db.execute('CREATE INDEX IF NOT EXISTS sessions_account_expiry ON account_sessions(account_id, expires)')
        db.execute('CREATE INDEX IF NOT EXISTS memberships_account ON memberships(account_id, project_id)')
        db.execute('CREATE INDEX IF NOT EXISTS projects_owner ON projects(owner)')
        db.execute('PRAGMA user_version=2')
        version = 2
    if version == 2:
        db.execute('CREATE TABLE account_events (id INTEGER PRIMARY KEY AUTOINCREMENT, account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, kind TEXT NOT NULL, occurred INTEGER NOT NULL, details TEXT NOT NULL)')
        db.execute('CREATE INDEX account_events_history ON account_events(account_id,id DESC)')
        db.execute('PRAGMA user_version=3')
        version = 3
    if version == 3:
        db.execute('CREATE TABLE recovery_codes (account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, digest TEXT NOT NULL, PRIMARY KEY(account_id,digest))')
        db.execute('PRAGMA user_version=4')
        version = 4
    if version == 4:
        db.execute('CREATE TABLE recovery_limits (username TEXT PRIMARY KEY, failures INTEGER NOT NULL, until INTEGER NOT NULL)')
        db.execute('CREATE INDEX recovery_limits_expiry ON recovery_limits(until)')
        db.execute('PRAGMA user_version=5')
        version = 5
    if version == 5:
        db.execute('CREATE TABLE account_totp (account_id INTEGER PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE, envelope TEXT NOT NULL, confirmed INTEGER NOT NULL DEFAULT 0 CHECK(confirmed IN (0,1)), expires INTEGER NOT NULL, last_counter INTEGER NOT NULL DEFAULT -1)')
        db.execute('PRAGMA user_version=6')
        version = 6
    if version == 6:
        db.execute('CREATE TABLE enrollment_limits (account_id INTEGER PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE, attempts INTEGER NOT NULL, until INTEGER NOT NULL)')
        db.execute('PRAGMA user_version=7')
        version = 7
    if version == 7:
        db.execute('CREATE TABLE workspace_sequence (singleton INTEGER PRIMARY KEY CHECK(singleton=1), last_id INTEGER NOT NULL)')
        db.execute('''INSERT INTO workspace_sequence SELECT 1, MAX(
            COALESCE((SELECT MAX(id) FROM projects), 0),
            COALESCE((SELECT MAX(CAST(json_extract(details, '$.workspace_id') AS INTEGER))
                FROM account_events WHERE kind LIKE 'workspace.%'), 0))''')
        db.execute('PRAGMA user_version=8')


class Store:
    def __init__(self, path):
        self.path = Path(path)

    def initialize(self):
        with self.transaction() as db:
            migrate(db)

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()
