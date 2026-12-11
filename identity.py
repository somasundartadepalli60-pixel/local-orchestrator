"""Single administrator, local bootstrap and expiring opaque sessions."""
import hashlib
import hmac
import secrets
import time


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()


def initialize(db, password):
    if not 12 <= len(password) <= 128:
        raise ValueError('Password must contain 12–128 characters')
    salt = secrets.token_bytes(16)
    db.execute('INSERT INTO identity VALUES (1, ?, ?)', (salt, password_hash(password, salt)))


def authenticate(db, password):
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return None
    row = db.execute('SELECT salt, verifier FROM identity WHERE id=1').fetchone()
    if not row or not hmac.compare_digest(password_hash(password, row[0]), row[1]):
        return None
    token = secrets.token_urlsafe(32)
    db.execute('DELETE FROM sessions WHERE expires < ?', (time.time(),))
    db.execute('INSERT INTO sessions VALUES (?, ?)', (token_digest(token), time.time()+3600))
    return token


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def authorized(db, token):
    return bool(token and db.execute('SELECT 1 FROM sessions WHERE token=? AND expires>?', (token_digest(token), time.time())).fetchone())
