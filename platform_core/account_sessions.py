"""Account-owned session inventory and revocation without exposing token digests."""
import hashlib
import time
from .security import digest, Denied


def public_id(session_digest):
    return hashlib.sha256(('session-inventory:' + session_digest).encode()).hexdigest()


def inventory(db, account_id, current_token, now=None):
    now = int(time.time()) if now is None else now
    current = digest(current_token)
    rows = db.execute(
        'SELECT digest, expires FROM account_sessions WHERE account_id=? AND expires>? ORDER BY expires DESC, digest',
        (account_id, now),
    )
    return [
        {'id': public_id(row['digest']), 'expires': row['expires'], 'current': row['digest'] == current}
        for row in rows
    ]


def revoke_other(db, account_id, current_token, session_id):
    current = digest(current_token)
    rows = db.execute('SELECT digest FROM account_sessions WHERE account_id=?', (account_id,))
    for row in rows:
        candidate = row['digest']
        if public_id(candidate) == session_id:
            if candidate == current:
                raise Denied('Use logout to revoke the current session')
            db.execute('DELETE FROM account_sessions WHERE account_id=? AND digest=?', (account_id, candidate))
            return True
    return False


def revoke_all_others(db, account_id, current_token):
    result = db.execute(
        'DELETE FROM account_sessions WHERE account_id=? AND digest<>?',
        (account_id, digest(current_token)),
    )
    return result.rowcount
