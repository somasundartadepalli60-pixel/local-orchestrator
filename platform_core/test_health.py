import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from .api import create_app
from .store import Store, SCHEMA_VERSION


class HealthTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'health.db'
        self.client = TestClient(create_app(self.path), base_url='http://127.0.0.1:8000')

    def test_ready_without_credentials(self):
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ready', 'database': 'ready'})
        self.assertEqual(response.headers['cache-control'], 'no-store')

    def test_incompatible_schema_is_unavailable(self):
        with Store(self.path).transaction() as db:
            db.execute(f'PRAGMA user_version={SCHEMA_VERSION + 1}')
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['status'], 'unavailable')

    def test_missing_database_directory(self):
        self.path.unlink()
        self.path.mkdir()
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(str(self.path), response.text)
