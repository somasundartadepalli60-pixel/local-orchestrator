"""Explicit administrator delegation with transactional audit and session revocation."""
from .security import Denied, Invalid
from .events import record


def set_administrator(db, actor, account_id, administrator):
    if not actor['administrator']:
        raise Denied('Administrator required')
    if actor['id'] == account_id:
        raise Invalid('Cannot change your own administrator role')
    row = db.execute('SELECT administrator, enabled FROM accounts WHERE id=?', (account_id,)).fetchone()
    if row is None:
        raise Invalid('Account not found')
    if administrator and not row['enabled']:
        raise Invalid('Cannot promote a suspended account')
    if bool(row['administrator']) == administrator:
        return {'administrator': administrator, 'changed': False, 'revoked_sessions': 0}
    db.execute('UPDATE accounts SET administrator=? WHERE id=?', (int(administrator), account_id))
    revoked = db.execute('DELETE FROM account_sessions WHERE account_id=?', (account_id,)).rowcount
    record(db, actor['id'], 'account.role_changed', {'account_id': account_id, 'administrator': administrator})
    return {'administrator': administrator, 'changed': True, 'revoked_sessions': revoked}
