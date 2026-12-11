"""Atomic workspace ownership transfer with explicit confirmation."""
from . import projects, events
from .security import Invalid, Conflict


def transfer(db, actor, key, recipient, revision, confirmation):
    project = projects.require(db, actor, key, 'members')
    if project['revision'] != revision:
        raise Conflict('Workspace changed; reload before transferring')
    if confirmation != project['name']:
        raise Invalid('Workspace name confirmation does not match')
    previous = project['owner']
    if recipient == previous:
        raise Invalid('Recipient already owns workspace')
    member = db.execute(
        'SELECT a.enabled FROM memberships m JOIN accounts a ON a.id=m.account_id '
        'WHERE m.project_id=? AND m.account_id=?', (key, recipient),
    ).fetchone()
    if not member or not member['enabled']:
        raise Invalid('Recipient must be an active workspace member')
    db.execute('UPDATE projects SET owner=?, revision=revision+1 WHERE id=?',
               (recipient, key))
    db.execute('DELETE FROM memberships WHERE project_id=? AND account_id=?',
               (key, recipient))
    db.execute('INSERT INTO memberships(project_id,account_id,role) VALUES(?,?,?) '
               'ON CONFLICT(project_id,account_id) DO UPDATE SET role=excluded.role',
               (key, previous, 'reader'))
    details = {'workspace_id': key, 'previous_owner': previous, 'new_owner': recipient}
    for account in {actor['id'], previous, recipient}:
        events.record(db, account, 'workspace.transferred', details)
    return dict(db.execute('SELECT * FROM projects WHERE id=?', (key,)).fetchone())
