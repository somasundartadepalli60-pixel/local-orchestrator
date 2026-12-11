"""RFC 6238 code calculation and replay-resistant counter selection."""
import base64
import hashlib
import hmac
import re
import secrets
import struct


def new_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode('ascii')


def code_at(secret, counter, digits=6):
    if counter < 0 or digits not in (6, 8):
        raise ValueError('Invalid TOTP parameters')
    key = base64.b32decode(secret, casefold=False)
    digest = hmac.new(key, struct.pack('>Q', counter), hashlib.sha1).digest()
    offset = digest[-1] & 15
    number = int.from_bytes(digest[offset:offset + 4], 'big') & 0x7fffffff
    return str(number % (10 ** digits)).zfill(digits)


def matching_counter(secret, code, timestamp, last_counter=-1):
    if not isinstance(code, str) or not re.fullmatch(r'[0-9]{6}', code):
        return None
    current = int(timestamp) // 30
    matches = []
    for counter in range(max(0, current - 1), current + 2):
        if hmac.compare_digest(code_at(secret, counter), code) and counter > last_counter:
            matches.append(counter)
    return max(matches) if matches else None
