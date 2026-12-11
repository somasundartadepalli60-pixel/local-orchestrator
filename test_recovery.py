import sqlite3
import unittest
from recovery import export_archive, import_archive, validate_archive
from workspace import initialize_workspace, save_draft, list_drafts


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        initialize_workspace(self.db)
        save_draft(self.db, 'example', 'network private')

    def tearDown(self):
        self.db.close()

    def test_roundtrip(self):
        archive = export_archive(self.db)
        self.db.execute('DELETE FROM drafts')
        self.assertEqual(import_archive(self.db, archive), {'imported': 1})
        self.assertEqual(list_drafts(self.db)[0]['source'], 'network private')

    def test_tampering(self):
        archive = export_archive(self.db)
        archive['payload']['drafts'][0]['source'] = 'network other'
        with self.assertRaisesRegex(ValueError, 'checksum'):
            validate_archive(archive)

    def test_no_overwrite(self):
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            import_archive(self.db, export_archive(self.db))
        self.assertEqual(len(list_drafts(self.db)), 1)

    def test_invalid_envelope(self):
        with self.assertRaises(ValueError):
            validate_archive([])
