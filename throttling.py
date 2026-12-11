"""Persistent local login throttling; callers hold a write transaction."""
import time


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS login_attempts(id INTEGER PRIMARY KEY CHECK(id=1), failures INTEGER NOT NULL, until REAL NOT NULL)')


def allowed(db, now=None):
    now = time.time() if now is None else now
    row = db.execute('SELECT until FROM login_attempts WHERE id=1').fetchone()
    return row is None or row[0] <= now


def record(db, success, now=None):
    now = time.time() if now is None else now
    if success:
        db.execute('DELETE FROM login_attempts')
        return
    row = db.execute('SELECT failures,until FROM login_attempts WHERE id=1').fetchone()
    failures = min(20, row[0]+1) if row and now-row[1]<900 else 1
    delay = min(300, 2**(failures-4)) if failures >= 5 else 0
    db.execute('INSERT INTO login_attempts VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET failures=excluded.failures,until=excluded.until',(failures,now+delay))
