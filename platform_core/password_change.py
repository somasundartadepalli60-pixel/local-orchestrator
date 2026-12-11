"""Authenticated password rotation with session invalidation."""
from argon2.exceptions import VerificationError
from .security import HASHER, Invalid, Denied, digest


def rotate(db, account_id, token, current_password, new_password):
    if not isinstance(new_password, str) or not 12 <= len(new_password) <= 128:
        raise Invalid('Password must contain 12–128 characters')
    row = db.execute('SELECT verifier FROM accounts WHERE id=? AND enabled=1', (account_id,)).fetchone()
    if not row:
        raise Denied('Account unavailable')
    try:
        HASHER.verify(row['verifier'], current_password)
    except VerificationError:
        raise Denied('Current password is incorrect') from None
    if current_password == new_password:
        raise Invalid('Choose a different password')
    db.execute('UPDATE accounts SET verifier=? WHERE id=?', (HASHER.hash(new_password), account_id))
    db.execute('DELETE FROM recovery_codes WHERE account_id=?', (account_id,))
    result = db.execute('DELETE FROM account_sessions WHERE account_id=? AND digest<>?',
                        (account_id, digest(token)))
    return result.rowcount
