"""Read-only database readiness checks without exposing host details."""
import sqlite3
from .store import SCHEMA_VERSION


def readiness(store):
    try:
        with store.transaction() as db:
            version = db.execute('PRAGMA user_version').fetchone()[0]
            foreign_keys = db.execute('PRAGMA foreign_keys').fetchone()[0]
            journal = db.execute('PRAGMA journal_mode').fetchone()[0]
            ready = version == SCHEMA_VERSION and foreign_keys == 1 and journal == 'wal'
    except sqlite3.Error:
        return {'status': 'unavailable', 'database': 'unavailable'}
    return {'status': 'ready' if ready else 'unavailable',
            'database': 'ready' if ready else 'unavailable'}
