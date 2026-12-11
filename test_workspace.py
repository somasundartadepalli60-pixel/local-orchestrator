import sqlite3
import unittest
from workspace import initialize_workspace, save_draft, list_drafts, delete_draft, inspect_workspace


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        initialize_workspace(self.db)

    def tearDown(self):
        self.db.close()

    def test_draft_lifecycle(self):
        save_draft(self.db, 'demo', 'network n')
        save_draft(self.db, 'demo', 'network n cidr=10.0.0.0/24')
        self.assertEqual(len(list_drafts(self.db)), 1)
        self.assertIn('cidr', list_drafts(self.db)[0]['source'])
        delete_draft(self.db, 'demo')
        self.assertEqual(list_drafts(self.db), [])

    def test_invalid_draft(self):
        with self.assertRaises(ValueError):
            save_draft(self.db, '../escape', 'network n')
        with self.assertRaises(ValueError):
            save_draft(self.db, 'demo', 'container a depends=missing')
        self.assertEqual(list_drafts(self.db), [])

    def test_graph(self):
        result = inspect_workspace('network n cidr=10.0.0.0/24\ncontainer a cpu=1 ram=2 depends=n\ncontainer b depends=a')
        self.assertEqual(result['graph']['depth'], 3)
        self.assertEqual(result['graph']['nodes'][0]['transitive_dependents'], ['a', 'b'])
        self.assertEqual(len(result['findings']), 2)

    def test_empty(self):
        self.assertEqual(inspect_workspace('')['graph']['depth'], 0)

    def test_missing_delete(self):
        with self.assertRaises(ValueError):
            delete_draft(self.db, 'missing')
