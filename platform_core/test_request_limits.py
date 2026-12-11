import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from .api import create_app


class RequestLimitTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        origin = 'http://127.0.0.1:8000'
        self.client = TestClient(create_app(Path(directory.name) / 'limit.db'),
                                 base_url=origin, headers={'Origin': origin})

    def test_large_body(self):
        result = self.client.post('/api/login', content=b'x' * 262145)
        self.assertEqual(result.status_code, 413)
        self.assertEqual(result.json(), {'error': 'Request too large'})

    def test_stream_without_length(self):
        result = self.client.post('/api/login', content=iter([b'x' * 200000, b'y' * 100000]))
        self.assertEqual(result.status_code, 413)

    def test_invalid_length(self):
        result = self.client.post('/api/login', content=b'{}', headers={'Content-Length': '-1'})
        self.assertEqual(result.status_code, 400)

    def test_small_body_reaches_validation(self):
        result = self.client.post('/api/login', json={})
        self.assertEqual(result.status_code, 422)
