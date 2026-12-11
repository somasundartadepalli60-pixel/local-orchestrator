"""Single-use offline account recovery credentials."""
import secrets
import re
from argon2.exceptions import VerificationError
from .security import HASHER, Invalid, Denied, digest, normalize


def issue(db, account_id, password):
    account = db.execute('SELECT verifier FROM accounts WHERE id=? AND enabled=1', (account_id,)).fetchone()
    if not account:
        raise Denied('Account unavailable')
    try:
        HASHER.verify(account['verifier'], password)
    except VerificationError:
        raise Denied('Invalid password') from None
    codes = [secrets.token_hex(20) for _ in range(8)]
    db.execute('DELETE FROM recovery_codes WHERE account_id=?', (account_id,))
    db.executemany('INSERT INTO recovery_codes(account_id,digest) VALUES(?,?)',
                   [(account_id, digest(code)) for code in codes])
    return codes


def reset(db, username, code, new_password):
    username = normalize(username)
    if not isinstance(code, str) or not re.fullmatch('[0-9a-f]{40}', code):
        raise Denied('Invalid recovery credentials')
    if not isinstance(new_password, str) or not 12 <= len(new_password) <= 128:
        raise Invalid('Password must contain 12–128 characters')
    row = db.execute('SELECT a.id FROM accounts a JOIN recovery_codes r ON r.account_id=a.id WHERE a.username=? AND a.enabled=1 AND r.digest=?',
                     (username, digest(code))).fetchone()
    if not row:
        raise Denied('Invalid recovery credentials')
    account_id = row['id']
    db.execute('UPDATE accounts SET verifier=? WHERE id=?', (HASHER.hash(new_password), account_id))
    # A recovery credential restores access even when the authenticator is lost.
    db.execute('DELETE FROM account_totp WHERE account_id=?', (account_id,))
    # Invalidate the entire old recovery set and all existing sessions.
    db.execute('DELETE FROM recovery_codes WHERE account_id=?', (account_id,))
    db.execute('DELETE FROM account_sessions WHERE account_id=?', (account_id,))
    db.execute('DELETE FROM login_limits WHERE username=?', (username,))
    return account_id
