"""Transactional authenticator enrollment; not yet connected to login."""
import time
from .security import Conflict, Denied
from .totp import new_secret, matching_counter


def begin(db, vault, account_id, now=None):
    now = int(time.time()) if now is None else now
    account = db.execute('SELECT enabled FROM accounts WHERE id=?', (account_id,)).fetchone()
    if not account or not account['enabled']:
        raise Denied('Account unavailable')
    existing = db.execute('SELECT confirmed FROM account_totp WHERE account_id=?', (account_id,)).fetchone()
    if existing and existing['confirmed']:
        raise Conflict('Authenticator already enrolled')
    secret = new_secret()
    db.execute('INSERT INTO account_totp(account_id,envelope,expires) VALUES(?,?,?) '
               'ON CONFLICT(account_id) DO UPDATE SET envelope=excluded.envelope,expires=excluded.expires,last_counter=-1',
               (account_id, vault.seal(account_id, secret), now + 300))
    return secret


def confirm(db, vault, account_id, code, now=None):
    now = int(time.time()) if now is None else now
    row = db.execute('SELECT * FROM account_totp WHERE account_id=?', (account_id,)).fetchone()
    if not row or row['confirmed'] or row['expires'] <= now:
        return False
    counter = matching_counter(vault.open(account_id, row['envelope']), code, now)
    if counter is None:
        return False
    db.execute('UPDATE account_totp SET confirmed=1,last_counter=?,expires=0 WHERE account_id=?', (counter, account_id))
    return True


def verify(db, vault, account_id, code, now=None):
    now = int(time.time()) if now is None else now
    row = db.execute('SELECT t.* FROM account_totp t JOIN accounts a ON a.id=t.account_id WHERE t.account_id=? AND t.confirmed=1 AND a.enabled=1', (account_id,)).fetchone()
    if not row:
        return False
    counter = matching_counter(vault.open(account_id, row['envelope']), code, now, row['last_counter'])
    if counter is None:
        return False
    return db.execute('UPDATE account_totp SET last_counter=? WHERE account_id=? AND last_counter<?', (counter, account_id, counter)).rowcount == 1
