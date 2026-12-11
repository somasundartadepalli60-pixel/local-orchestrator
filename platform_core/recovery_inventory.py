"""Authenticated recovery credential inventory and revocation."""
from . import security
from argon2.exceptions import VerificationError


def inventory(db, account_id):
    count = db.execute('SELECT COUNT(*) FROM recovery_codes WHERE account_id=?',
                       (account_id,)).fetchone()[0]
    return {'configured': count > 0, 'remaining': count}


def revoke(db, account_id, password):
    account = db.execute('SELECT verifier FROM accounts WHERE id=? AND enabled=1',
                         (account_id,)).fetchone()
    if not account or not isinstance(password, str) or not 1 <= len(password) <= 128:
        raise security.Denied('Invalid credentials')
    try:
        security.HASHER.verify(account['verifier'], password)
    except VerificationError:
        raise security.Denied('Invalid credentials') from None
    return db.execute('DELETE FROM recovery_codes WHERE account_id=?',
                      (account_id,)).rowcount
