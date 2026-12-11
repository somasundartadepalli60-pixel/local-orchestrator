"""Load a persistent vault without silently replacing a lost key."""
from .key_store import load_or_create_key, KeyStoreError
from .secret_vault import SecretVault


def open_vault(store, directory):
    with store.transaction() as db:
        rows = db.execute('SELECT account_id,envelope FROM account_totp').fetchall()
        key = load_or_create_key(directory, allow_create=not rows)
        vault = SecretVault(key)
        for row in rows:
            try:
                vault.open(row['account_id'], row['envelope'])
            except ValueError as exc:
                raise KeyStoreError('Vault cannot decrypt existing authenticator records') from exc
        return vault
