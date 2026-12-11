"""Bound recovery attempts independently of ordinary login attempts."""
import time
from .security import normalize

WINDOW = 300
MAX_FAILURES = 5


def allowed(db, username, now=None):
    now = int(time.time()) if now is None else now
    row = db.execute('SELECT failures, until FROM recovery_limits WHERE username=?',
                     (normalize(username),)).fetchone()
    return not row or row['until'] <= now or row['failures'] < MAX_FAILURES


def failure(db, username, now=None):
    now = int(time.time()) if now is None else now
    db.execute('DELETE FROM recovery_limits WHERE until<=?', (now,))
    db.execute('INSERT INTO recovery_limits VALUES(?,?,?) ON CONFLICT(username) DO UPDATE SET failures=failures+1',
               (normalize(username), 1, now+WINDOW))


def clear(db, username):
    db.execute('DELETE FROM recovery_limits WHERE username=?', (normalize(username),))
