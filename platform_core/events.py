"""Transactional account activity journal with bounded pagination."""
import json
import time
from .security import Invalid

EVENT_TYPES = frozenset({'account.created', 'session.login', 'session.logout', 'password.changed', 'workspace.created', 'workspace.updated', 'workspace.member_granted', 'workspace.member_removed', 'workspace.deleted', 'account.status_changed', 'account.role_changed', 'workspace.transferred', 'recovery.revoked', 'recovery.issued', 'recovery.used', 'authenticator.disabled'})


def record(db, account_id, kind, details=None):
    if kind not in EVENT_TYPES:
        raise Invalid('Unknown activity type')
    payload = json.dumps(details or {}, sort_keys=True, separators=(',', ':'))
    if len(payload) > 2048:
        raise Invalid('Activity details exceed limit')
    return db.execute(
        'INSERT INTO account_events(account_id,kind,occurred,details) VALUES(?,?,?,?)',
        (account_id, kind, int(time.time()), payload),
    ).lastrowid


def history(db, account_id, before=None, limit=50):
    if not 1 <= limit <= 100 or (before is not None and before < 1):
        raise Invalid('Invalid activity pagination')
    rows = db.execute(
        'SELECT id,kind,occurred,details FROM account_events '
        'WHERE account_id=? AND (? IS NULL OR id<?) ORDER BY id DESC LIMIT ?',
        (account_id, before, before, limit + 1),
    ).fetchall()
    items = [dict(id=row['id'], kind=row['kind'], occurred=row['occurred'],
                  details=json.loads(row['details'])) for row in rows[:limit]]
    return {'items': items, 'next_before': items[-1]['id'] if len(rows) > limit else None}
