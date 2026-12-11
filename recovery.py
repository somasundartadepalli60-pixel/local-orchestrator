"""Portable, validated configuration archives; never restore credentials or runtime state."""
import hashlib
import json
from compiler import compile_config
from workspace import save_draft, list_drafts


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def export_archive(db):
    payload = {'version': 1, 'drafts': [{'name': d['name'], 'source': d['source']} for d in list_drafts(db)]}
    return {'payload': payload, 'sha256': hashlib.sha256(canonical(payload).encode()).hexdigest()}


def validate_archive(archive):
    if not isinstance(archive, dict) or set(archive) != {'payload', 'sha256'}:
        raise ValueError('Invalid archive envelope')
    payload = archive['payload']
    if not isinstance(payload, dict) or set(payload) != {'version', 'drafts'} or payload['version'] != 1:
        raise ValueError('Unsupported archive format')
    if hashlib.sha256(canonical(payload).encode()).hexdigest() != archive['sha256']:
        raise ValueError('Archive checksum mismatch')
    drafts = payload['drafts']
    if not isinstance(drafts, list) or len(drafts) > 100:
        raise ValueError('Invalid draft collection')
    from compiler import NAME
    names = set()
    for draft in drafts:
        if not isinstance(draft, dict) or set(draft) != {'name', 'source'}:
            raise ValueError('Invalid draft record')
        name = draft['name']
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in names:
            raise ValueError('Invalid or duplicate draft name')
        names.add(name)
        compile_config(draft['source'])
    return drafts


def import_archive(db, archive):
    drafts = validate_archive(archive)
    existing = {d['name'] for d in list_drafts(db)}
    if existing.intersection(d['name'] for d in drafts):
        raise ValueError('Import would overwrite existing drafts')
    if len(existing) + len(drafts) > 100:
        raise ValueError('Draft limit reached')
    db.execute('SAVEPOINT archive_import')
    try:
        for draft in drafts:
            save_draft(db, draft['name'], draft['source'])
    except Exception:
        db.execute('ROLLBACK TO archive_import')
        db.execute('RELEASE archive_import')
        raise
    db.execute('RELEASE archive_import')
    return {'imported': len(drafts)}
