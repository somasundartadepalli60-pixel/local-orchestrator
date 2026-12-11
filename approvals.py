"""Bind simulated deployment approval to an immutable plan and state revision."""
import secrets
import time
from reconciliation import digest


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS approvals(token TEXT PRIMARY KEY, revision INTEGER NOT NULL, fingerprint TEXT NOT NULL, expires REAL NOT NULL)')


def revision(db):
    return db.execute('SELECT COALESCE(MAX(id),0) FROM revisions').fetchone()[0]


def issue(db, resources):
    token = secrets.token_urlsafe(32)
    db.execute('DELETE FROM approvals WHERE expires <= ?', (time.time(),))
    db.execute('INSERT INTO approvals VALUES (?,?,?,?)', (token, revision(db), digest(resources), time.time()+300))
    return token


def consume(db, token, resources):
    if not isinstance(token, str):
        raise ValueError('Preview and approve a plan first')
    row = db.execute('SELECT revision,fingerprint,expires FROM approvals WHERE token=?', (token,)).fetchone()
    if not row or row[0] != revision(db) or row[1] != digest(resources) or row[2] <= time.time():
        raise ValueError('Plan expired, changed or stale; preview again')
    db.execute('DELETE FROM approvals WHERE token=?', (token,))
