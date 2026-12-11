"""Persistent local drafts and deterministic infrastructure inspection."""
import json
from collections import Counter, deque
from compiler import compile_config, NAME
from reconciliation import digest
from topology import topology


def initialize_workspace(db):
    db.execute('''CREATE TABLE IF NOT EXISTS drafts (
        name TEXT PRIMARY KEY, source TEXT NOT NULL,
        digest TEXT NOT NULL, updated TEXT DEFAULT CURRENT_TIMESTAMP
    )''')


def save_draft(db, name, source):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError('Invalid draft name')
    resources = compile_config(source)
    if not db.execute('SELECT 1 FROM drafts WHERE name=?', (name,)).fetchone():
        if db.execute('SELECT count(*) FROM drafts').fetchone()[0] >= 100:
            raise ValueError('Draft limit reached')
    fingerprint = digest(resources)
    db.execute('''INSERT INTO drafts(name,source,digest) VALUES(?,?,?)
        ON CONFLICT(name) DO UPDATE SET source=excluded.source,
        digest=excluded.digest, updated=CURRENT_TIMESTAMP''', (name, source, fingerprint))
    return {'name': name, 'digest': fingerprint}


def list_drafts(db):
    return [dict(name=n, source=s, digest=d, updated=u) for n,s,d,u in
            db.execute('SELECT name,source,digest,updated FROM drafts ORDER BY name')]


def delete_draft(db, name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError('Invalid draft name')
    if not db.execute('DELETE FROM drafts WHERE name=?', (name,)).rowcount:
        raise ValueError('Draft not found')
    return {'deleted': name}


def inspect_graph(resources):
    levels = {}
    downstream = {r['name']: [] for r in resources}
    for r in resources:
        levels[r['name']] = max((levels[d]+1 for d in r['depends']), default=0)
        for dep in r['depends']:
            downstream[dep].append(r['name'])
    nodes = []
    for r in resources:
        name = r['name']
        visited = set()
        queue = deque(downstream[name])
        while queue:
            child = queue.popleft()
            if child not in visited:
                visited.add(child)
                queue.extend(downstream[child])
        nodes.append({'name': name, 'kind': r['kind'], 'level': levels[name],
                      'direct_dependents': len(downstream[name]),
                      'transitive_dependents': sorted(visited)})
    return {'nodes': nodes, 'depth': max(levels.values(), default=-1)+1,
            'counts': dict(Counter(r['kind'] for r in resources))}


def security_findings(resources):
    findings = []
    networks = {r['name'] for r in resources if r['kind']=='network' and 'cidr' in r}
    for r in resources:
        if r['kind'] in ('server', 'microvm', 'container'):
            if not r['cpu'] or not r['ram']:
                findings.append({'resource': r['name'], 'rule': 'compute-quota',
                                 'message': 'Explicit CPU and RAM limits are missing'})
            if not networks.intersection(r['depends']):
                findings.append({'resource': r['name'], 'rule': 'network-membership',
                                 'message': 'No explicitly addressed network dependency'})
        if r['kind']=='network' and 'cidr' not in r:
            findings.append({'resource': r['name'], 'rule': 'network-cidr',
                             'message': 'Network has no explicit CIDR'})
    return findings


def inspect_workspace(source):
    resources = compile_config(source)
    return {'graph': inspect_graph(resources), 'networks': topology(resources),
            'findings': security_findings(resources), 'digest': digest(resources),
            'mode': 'simulation'}
