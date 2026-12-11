import base64
import unittest
from .totp import code_at, matching_counter, new_secret


class TotpTests(unittest.TestCase):
    def test_rfc_vectors(self):
        secret = base64.b32encode(b'12345678901234567890').decode()
        for timestamp, expected in [(59, '94287082'), (1111111109, '07081804'),
                                    (1111111111, '14050471'), (1234567890, '89005924'),
                                    (2000000000, '69279037'), (20000000000, '65353130')]:
            with self.subTest(timestamp=timestamp):
                self.assertEqual(code_at(secret, timestamp // 30, 8), expected)

    def test_replay(self):
        secret = new_secret()
        code = code_at(secret, 100)
        self.assertEqual(matching_counter(secret, code, 3000), 100)
        self.assertIsNone(matching_counter(secret, code, 3000, 100))

    def test_clock_skew(self):
        secret = new_secret()
        self.assertEqual(matching_counter(secret, code_at(secret, 99), 3000), 99)
        self.assertEqual(matching_counter(secret, code_at(secret, 101), 3000), 101)

    def test_invalid_codes(self):
        for code in (None, 123456, '12345', 'abcdef', '１２３４５６'):
            self.assertIsNone(matching_counter(new_secret(), code, 3000))
