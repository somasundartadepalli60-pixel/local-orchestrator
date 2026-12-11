"""Persistent per-account budget for authenticator enrollment requests."""
import time

WINDOW = 300
MAX_ATTEMPTS = 5


def consume(db, account_id, now=None):
    """Reserve an attempt transactionally, or return seconds until retry."""
    now = int(time.time()) if now is None else now
    row = db.execute('SELECT attempts, until FROM enrollment_limits WHERE account_id=?', (account_id,)).fetchone()
    if row and row['until'] > now:
        if row['attempts'] >= MAX_ATTEMPTS:
            return row['until'] - now
        db.execute('UPDATE enrollment_limits SET attempts=attempts+1 WHERE account_id=?', (account_id,))
    else:
        db.execute('INSERT INTO enrollment_limits VALUES(?,?,?) ON CONFLICT(account_id) DO UPDATE SET attempts=excluded.attempts,until=excluded.until', (account_id, 1, now+WINDOW))
    return 0
