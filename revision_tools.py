"""Read-only revision comparison and portable configuration export."""
import json
from reconciliation import digest, plan


def load_revision(db, revision):
    if type(revision) is not int or revision < 1:
        raise ValueError('Invalid revision identifier')
    row = db.execute('SELECT payload FROM revisions WHERE id=?',(revision,)).fetchone()
    if row is None:
        raise ValueError('Unknown revision')
    return json.loads(row[0])


def compare_revisions(db, first, second):
    before = load_revision(db, first)
    after = load_revision(db, second)
    return {'from':first,'to':second,'changes':plan(before,after),'before_digest':digest(before),'after_digest':digest(after)}


def export_revision(db, revision):
    resources = load_revision(db, revision)
    lines = []
    for resource in resources:
        fields = [resource['kind'],resource['name']]
        for key in ('cpu','ram','cidr'):
            if key in resource:
                fields.append(f'{key}={resource[key]}')
        if resource['depends']:
            fields.append('depends='+','.join(resource['depends']))
        lines.append(' '.join(fields))
    return {'revision':revision,'source':'\n'.join(lines),'digest':digest(resources)}
