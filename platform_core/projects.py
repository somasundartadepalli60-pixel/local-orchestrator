"""Workspace authorization and optimistic concurrency."""
import re
from .security import Denied, Invalid, Conflict
from .events import record

PERMISSIONS = {
    'owner': frozenset({'read','edit','members','delete','audit'}),
    'operator': frozenset({'read','edit'}),
    'developer': frozenset({'read','edit'}),
    'auditor': frozenset({'read','audit'}),
    'reader': frozenset({'read'}),
}

def resolve_access(db, actor, project_id):
    project = db.execute('SELECT * FROM projects WHERE id=?', (project_id,)).fetchone()
    if not project:
        raise Denied('Workspace unavailable')
    role = 'owner' if actor['administrator'] or project['owner']==actor['id'] else None
    if role is None:
        membership = db.execute('SELECT role FROM memberships WHERE project_id=? AND account_id=?', (project_id,actor['id'])).fetchone()
        role = membership['role'] if membership else None
    return dict(project), role

def require(db, actor, project_id, permission):
    project, role = resolve_access(db, actor, project_id)
    if permission not in PERMISSIONS.get(role, ()):
        raise Denied('Workspace unavailable or permission denied')
    return dict(project)

def validate(name, environment):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,79}', name):
        raise Invalid('Invalid workspace name')
    if environment not in ('development','testing','production'):
        raise Invalid('Invalid environment')

def create(db, actor, name, environment):
    validate(name, environment)
    if db.execute('SELECT 1 FROM projects WHERE name=?', (name,)).fetchone():
        raise Conflict('Workspace name unavailable')
    db.execute('UPDATE workspace_sequence SET last_id=last_id+1 WHERE singleton=1')
    key = db.execute('SELECT last_id FROM workspace_sequence WHERE singleton=1').fetchone()[0]
    db.execute('INSERT INTO projects(id,name,owner,environment) VALUES(?,?,?,?)', (key,name,actor['id'],environment))
    record(db, actor['id'], 'workspace.created', {'workspace_id': key})
    return require(db,actor,key,'read')

def listing(db, actor):
    return [dict(row) for row in db.execute('SELECT DISTINCT p.* FROM projects p LEFT JOIN memberships m ON m.project_id=p.id WHERE ?=1 OR p.owner=? OR m.account_id=? ORDER BY p.name', (actor['administrator'],actor['id'],actor['id']))]

def update(db, actor, key, name, environment, revision):
    require(db,actor,key,'edit')
    validate(name,environment)
    if db.execute('SELECT 1 FROM projects WHERE name=? AND id<>?', (name,key)).fetchone():
        raise Conflict('Workspace name unavailable')
    if not db.execute('UPDATE projects SET name=?,environment=?,revision=revision+1 WHERE id=? AND revision=?', (name,environment,key,revision)).rowcount:
        raise Conflict('Workspace changed; reload before editing')
    record(db, actor['id'], 'workspace.updated', {'workspace_id': key, 'revision': revision + 1})
    return require(db,actor,key,'read')

def grant(db, actor, key, account_id, role):
    project = require(db,actor,key,'members')
    if role not in PERMISSIONS or role=='owner' or account_id==project['owner']:
        raise Invalid('Invalid membership')
    if not db.execute('SELECT 1 FROM accounts WHERE id=? AND enabled=1', (account_id,)).fetchone():
        raise Invalid('Account unavailable')
    db.execute('INSERT INTO memberships VALUES(?,?,?) ON CONFLICT(project_id,account_id) DO UPDATE SET role=excluded.role', (key,account_id,role))

    record(db, actor['id'], 'workspace.member_granted', {'workspace_id': key, 'account_id': account_id, 'role': role})

def members(db, actor, key):
    project = require(db, actor, key, 'members')
    rows = db.execute('''SELECT a.id AS account_id, a.username, a.enabled, m.role
        FROM memberships m JOIN accounts a ON a.id=m.account_id
        WHERE m.project_id=? ORDER BY a.username''', (key,))
    owner = db.execute('SELECT id AS account_id, username, enabled FROM accounts WHERE id=?',
                       (project['owner'],)).fetchone()
    return [dict(owner, role='owner')] + [dict(row) for row in rows]


def remove_member(db, actor, key, account_id):
    project = require(db, actor, key, 'members')
    if account_id == project['owner']:
        raise Invalid('Workspace owner cannot be removed')
    removed = bool(db.execute('DELETE FROM memberships WHERE project_id=? AND account_id=?',
                              (key, account_id)).rowcount)
    if removed:
        record(db, actor['id'], 'workspace.member_removed', {'workspace_id': key, 'account_id': account_id})
    return removed


def delete(db, actor, key, revision, confirmation):
    """Delete metadata only after authorization and explicit name confirmation."""
    project = require(db, actor, key, 'delete')
    if confirmation != project['name']:
        raise Invalid('Workspace name confirmation does not match')
    if project['revision'] != revision:
        raise Conflict('Workspace changed; reload before deleting')
    db.execute('DELETE FROM projects WHERE id=? AND revision=?', (key, revision))
    record(db, actor['id'], 'workspace.deleted', {'workspace_id': key, 'revision': revision})


def effective_permissions(db, actor, key):
    _, role = resolve_access(db, actor, key)
    permissions = PERMISSIONS.get(role, ())
    if 'read' not in permissions:
        raise Denied('Workspace unavailable or permission denied')
    return {'project_id': key, 'role': role, 'permissions': sorted(permissions)}
