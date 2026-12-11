"""Administrative account discovery without exposing credential material."""
from .security import Denied, Invalid


def listing(db, actor, after=0, limit=50, prefix=''):
    if not actor['administrator']:
        raise Denied('Administrator required')
    if after < 0 or not 1 <= limit <= 100 or len(prefix) > 64:
        raise Invalid('Invalid directory filter')
    prefix = prefix.lower()
    rows = db.execute('''SELECT id, username, enabled, administrator
        FROM accounts WHERE id > ? AND substr(username, 1, ?) = ?
        ORDER BY id LIMIT ?''', (after, len(prefix), prefix, limit + 1)).fetchall()
    items = [dict(row) for row in rows[:limit]]
    for item in items:
        item['enabled'] = bool(item['enabled'])
        item['administrator'] = bool(item['administrator'])
    return {'items': items, 'next_after': items[-1]['id'] if len(rows) > limit else None}
