"""Account credentials and revocable sessions."""
import hashlib
import re
import secrets
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

HASHER = PasswordHasher()
DUMMY = HASHER.hash(secrets.token_urlsafe(32))

class Denied(Exception):
    pass

class Invalid(Exception):
    pass

class Conflict(Exception):
    pass

def normalize(username):
    if not isinstance(username, str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{3,64}', username):
        raise Invalid('Invalid username')
    return username.lower()

def register(db, username, password, administrator=False):
    username = normalize(username)
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise Invalid('Password must contain 12–128 characters')
    if db.execute('SELECT 1 FROM accounts WHERE username=?', (username,)).fetchone():
        raise Conflict('Username unavailable')
    return db.execute('INSERT INTO accounts(username,verifier,administrator) VALUES(?,?,?)',
                      (username, HASHER.hash(password), int(administrator))).lastrowid

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def login(db, username, password, now=None, *, otp=None, vault=None):
    now = int(time.time()) if now is None else now
    username = normalize(username)
    limit = db.execute('SELECT * FROM login_limits WHERE username=?', (username,)).fetchone()
    if limit and limit['until'] > now and limit['failures'] >= 5:
        return None
    account = db.execute('SELECT * FROM accounts WHERE username=?', (username,)).fetchone()
    valid = False
    if isinstance(password, str) and len(password) <= 128:
        try:
            valid = HASHER.verify(account['verifier'] if account else DUMMY, password)
        except VerificationError:
            pass
    if valid and account and account['enabled']:
        enrolled = db.execute('SELECT 1 FROM account_totp WHERE account_id=? AND confirmed=1', (account['id'],)).fetchone()
        if enrolled:
            from .totp_enrollment import verify
            valid = vault is not None and isinstance(otp, str) and verify(db, vault, account['id'], otp, now)
    if not valid or not account or not account['enabled']:
        failures = limit['failures'] + 1 if limit and limit['until'] > now else 1
        db.execute('INSERT INTO login_limits VALUES(?,?,?) ON CONFLICT(username) DO UPDATE SET failures=excluded.failures,until=excluded.until',
                   (username, failures, now+300))
        return None
    db.execute('DELETE FROM login_limits WHERE username=?', (username,))
    db.execute('DELETE FROM account_sessions WHERE expires<=?', (now,))
    token = secrets.token_urlsafe(32)
    db.execute('INSERT INTO account_sessions VALUES(?,?,?)', (digest(token), account['id'], now+3600))
    return token

def principal(db, token, now=None):
    now = int(time.time()) if now is None else now
    if not token or len(token)>128:
        raise Denied('Authentication required')
    account = db.execute('SELECT a.id,a.username,a.administrator FROM accounts a JOIN account_sessions s ON s.account_id=a.id WHERE s.digest=? AND s.expires>? AND a.enabled=1', (digest(token),now)).fetchone()
    if not account:
        raise Denied('Authentication required')
    return dict(account)

def revoke(db, token):
    db.execute('DELETE FROM account_sessions WHERE digest=?', (digest(token),))
