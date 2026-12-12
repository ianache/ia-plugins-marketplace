#!/usr/bin/env python3
"""Tests for partial promotion feature"""

import unittest
from promote_selective import promote_selective, check_promotable


class TestPromoteSelective(unittest.TestCase):
    """Test selective promotion of multi-document outputs"""

    def test_promotes_eligible_docs(self):
        """Eligible documents are promoted"""
        docs = [
            {'path': 'doc1.md', 'content': '# Title\n\n## Section\n\nContent here.'},
            {'path': 'doc2.md', 'content': '# Title\n\n## Section\n\nMore content.'},
        ]

        result = promote_selective('run-001', docs)

        self.assertEqual(len(result['promoted']), 2)
        self.assertEqual(len(result['blocked']), 0)
        self.assertEqual(result['status'], 'success')

    def test_blocks_docs_with_tbd(self):
        """Documents with TBD are blocked"""
        docs = [
            {'path': 'doc1.md', 'content': '# Title\n\n## Section\n\nContent here.'},
            {'path': 'doc2.md', 'content': '# Title\n\n## Section\n\nTBD'},
        ]

        result = promote_selective('run-001', docs)

        self.assertEqual(len(result['promoted']), 1)
        self.assertEqual(len(result['blocked']), 1)
        self.assertEqual(result['status'], 'partial')
        self.assertIn('TBD', result['blocked'][0]['reason'])

    def test_blocks_docs_with_has_assumptions(self):
        """Documents with has-assumptions condition are blocked"""
        docs = [
            {
                'path': 'doc1.md',
                'content': '---\nx-condition: has-assumptions\n---\n\n# Title\n\nContent'
            },
        ]

        result = promote_selective('run-001', docs)

        self.assertEqual(len(result['promoted']), 0)
        self.assertEqual(len(result['blocked']), 1)
        self.assertIn('has-assumptions', result['blocked'][0]['reason'])

    def test_partial_promotion_mixed_docs(self):
        """Mix of eligible and blocked documents"""
        docs = [
            {'path': 'eligible1.md', 'content': '# Title\n\nValid content.'},
            {'path': 'blocked1.md', 'content': '# Title\n\nTBD'},
            {'path': 'eligible2.md', 'content': '# Title\n\nMore valid.'},
            {'path': 'blocked2.md', 'content': '---\nx-condition: incomplete\n---\n\nContent'},
        ]

        result = promote_selective('run-001', docs)

        self.assertEqual(len(result['promoted']), 2)
        self.assertEqual(len(result['blocked']), 2)
        self.assertEqual(result['status'], 'partial')

        promoted_names = [p.split('/')[-1] for p in result['promoted']]
        self.assertIn('eligible1.md', promoted_names)
        self.assertIn('eligible2.md', promoted_names)

    def test_check_promotable_empty_sections(self):
        """Detects empty sections"""
        content = '# Document\n\n## Section1\n\n## Section2\n\nContent here.'
        reason = check_promotable(content)

        self.assertIsNotNone(reason)
        self.assertIn('empty section', reason)

    def test_check_promotable_por_definir(self):
        """Detects 'por definir' marker"""
        content = '# Document\n\n## Section\n\nPor definir'
        reason = check_promotable(content)

        self.assertIsNotNone(reason)
        self.assertIn('por definir', reason)


if __name__ == "__main__":
    unittest.main(verbosity=2)
