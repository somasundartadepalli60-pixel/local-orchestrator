"""Privileged workspace journal, scoped to a single existing workspace."""
import json
from . import projects
from .security import Invalid


def history(db, actor, key, before=None, limit=50, kind=None):
    projects.require(db, actor, key, 'audit')
    if not 1 <= limit <= 100 or (before is not None and before < 1):
        raise Invalid('Invalid activity pagination')
    from .events import EVENT_TYPES
    if kind is not None and (kind not in EVENT_TYPES or not kind.startswith('workspace.')):
        raise Invalid('Invalid workspace activity type')
    rows = db.execute('''SELECT id, account_id, kind, occurred, details
        FROM account_events WHERE kind LIKE 'workspace.%'
        AND json_extract(details, '$.workspace_id') = ?
        AND (? IS NULL OR kind = ?)
        AND (? IS NULL OR id < ?) ORDER BY id DESC LIMIT ?''',
        (key, kind, kind, before, before, limit + 1)).fetchall()
    items = [dict(id=row['id'], account_id=row['account_id'], kind=row['kind'],
                  occurred=row['occurred'], details=json.loads(row['details']))
             for row in rows[:limit]]
    return {'items': items, 'next_before': items[-1]['id'] if len(rows) > limit else None}
