#!/usr/bin/env python3
"""Tests for hash collision safety"""

import unittest
from hash_collision_safety import CollisionSafeRegistry


class TestHashCollisionSafety(unittest.TestCase):
    """Test collision-safe registry implementation"""

    def setUp(self):
        self.registry = CollisionSafeRegistry()

    def test_register_new_document(self):
        """Can register new document"""
        doc = "# Document\n\nContent here."
        success = self.registry.register("doc1.md", doc)

        self.assertTrue(success)
        self.assertEqual(len(self.registry.registry), 1)

    def test_reject_duplicate_document(self):
        """Rejects duplicate document registration"""
        doc = "# Document\n\nContent here."

        # First registration
        success1 = self.registry.register("doc1.md", doc)
        self.assertTrue(success1)

        # Second registration (same content)
        success2 = self.registry.register("doc1.md", doc)
        self.assertFalse(success2)

    def test_register_different_documents(self):
        """Can register multiple different documents"""
        doc1 = "# Document 1\n\nContent A"
        doc2 = "# Document 2\n\nContent B"

        success1 = self.registry.register("doc1.md", doc1)
        success2 = self.registry.register("doc2.md", doc2)

        self.assertTrue(success1)
        self.assertTrue(success2)
        self.assertEqual(len(self.registry.registry), 2)

    def test_lookup_finds_registered_doc(self):
        """Lookup finds registered document"""
        doc = "# Document\n\nContent."
        self.registry.register("doc.md", doc, {'status': 'promoted'})

        found, path = self.registry.lookup(doc)

        self.assertTrue(found)
        self.assertEqual(path, "doc.md")

    def test_lookup_not_found(self):
        """Lookup returns not found for unregistered doc"""
        doc1 = "# Document 1\n\nContent A"
        doc2 = "# Document 2\n\nContent B"

        self.registry.register("doc1.md", doc1)

        found, reason = self.registry.lookup(doc2)

        self.assertFalse(found)
        self.assertIn("Not found", reason)

    def test_is_already_promoted_true(self):
        """Detects already promoted document"""
        doc = "# Document\n\nContent."
        self.registry.register("doc.md", doc, {'status': 'promoted'})

        promoted, path = self.registry.is_already_promoted(doc)

        self.assertTrue(promoted)
        self.assertEqual(path, "doc.md")

    def test_is_already_promoted_false(self):
        """Returns false for non-promoted document"""
        doc = "# Document\n\nContent."

        promoted, reason = self.registry.is_already_promoted(doc)

        self.assertFalse(promoted)

    def test_fingerprint_includes_size_line_count(self):
        """Fingerprint includes size and line count"""
        doc = "# Title\n\n## Section\n\nContent"
        fingerprint = self.registry._compute_fingerprint(doc)

        self.assertIn('sha256', fingerprint)
        self.assertIn('size', fingerprint)
        self.assertIn('line_count', fingerprint)
        self.assertEqual(fingerprint['line_count'], 4)  # 4 newlines

    def test_similar_content_different_docs(self):
        """Similar but different content registers separately"""
        doc1 = "# Document\n\nContent A"
        doc2 = "# Document\n\nContent B"  # Different content

        success1 = self.registry.register("doc1.md", doc1)
        success2 = self.registry.register("doc2.md", doc2)

        self.assertTrue(success1)
        self.assertTrue(success2)
        self.assertEqual(len(self.registry.registry), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
