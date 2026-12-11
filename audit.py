"""Local hash-linked audit history; not resistant to a privileged database rewrite."""
from reconciliation import digest


def append(db, action, detail):
    row = db.execute('SELECT hash FROM audit ORDER BY id DESC LIMIT 1').fetchone()
    previous = row[0] if row else 'genesis'
    checksum = digest([previous, action, detail])
    db.execute('INSERT INTO audit(action,detail,hash) VALUES (?,?,?)', (action, detail, checksum))


def verify(rows):
    previous = 'genesis'
    for action, detail, checksum in rows:
        if digest([previous, action, detail]) != checksum:
            return False
        previous = checksum
    return True
