"""Administrative account suspension with immediate session invalidation."""
from .security import Denied, Invalid
from .events import record


def set_enabled(db, actor, account_id, enabled):
    if not actor['administrator']:
        raise Denied('Administrator required')
    if actor['id'] == account_id:
        raise Invalid('Cannot change your own account status')
    row = db.execute('SELECT enabled FROM accounts WHERE id=?', (account_id,)).fetchone()
    if row is None:
        raise Invalid('Account not found')
    if bool(row['enabled']) == enabled:
        return {'enabled': enabled, 'changed': False, 'revoked_sessions': 0}
    db.execute('UPDATE accounts SET enabled=? WHERE id=?', (int(enabled), account_id))
    revoked = 0
    if not enabled:
        revoked = db.execute('DELETE FROM account_sessions WHERE account_id=?', (account_id,)).rowcount
    record(db, actor['id'], 'account.status_changed', {'account_id': account_id, 'enabled': enabled})
    return {'enabled': enabled, 'changed': True, 'revoked_sessions': revoked}
