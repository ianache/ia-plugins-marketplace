#!/usr/bin/env python3
"""Tests for cross-plugin dependency tracking"""

import unittest
from cross_plugin_dependency_tracker import DependencyGraph


class TestCrossPluginDependencies(unittest.TestCase):
    """Test cross-plugin dependency tracking"""

    def setUp(self):
        self.tracker = DependencyGraph()

    def test_register_simple_dependency(self):
        """Can register simple dependency"""
        self.tracker.register_dependency('arch.md', 'api.md')

        self.assertIn('arch.md', self.tracker.graph)
        self.assertIn('api.md', self.tracker.graph['arch.md'])

    def test_register_multiple_dependents(self):
        """Document can have multiple dependents"""
        self.tracker.register_dependency('arch.md', 'api.md')
        self.tracker.register_dependency('arch.md', 'web.md')

        self.assertEqual(len(self.tracker.graph['arch.md']), 2)

    def test_on_promotion_no_dependents(self):
        """Promotion with no dependents"""
        result = self.tracker.on_promotion('arch.md')

        self.assertEqual(result['status'], 'promoted_no_dependents')
        self.assertEqual(len(result['dependents']), 0)

    def test_on_promotion_with_dependents(self):
        """Promotion with dependents triggers recommendation"""
        self.tracker.register_dependency('arch.md', 'api.md')
        self.tracker.register_dependency('arch.md', 'web.md')

        result = self.tracker.on_promotion('arch.md')

        self.assertEqual(result['status'], 'promoted_with_dependents')
        self.assertEqual(len(result['dependents']), 2)
        self.assertEqual(result['action'], 'recommend_re_validation')

    def test_get_dependents(self):
        """Get list of dependents"""
        self.tracker.register_dependency('arch.md', 'api.md')
        self.tracker.register_dependency('arch.md', 'web.md')

        dependents = self.tracker.get_dependents('arch.md')

        self.assertEqual(len(dependents), 2)
        self.assertIn('api.md', dependents)
        self.assertIn('web.md', dependents)

    def test_transitive_dependents_one_level(self):
        """Get transitive dependents (one level)"""
        self.tracker.register_dependency('arch.md', 'api.md')

        transitive = self.tracker.get_transitive_dependents('arch.md')

        self.assertEqual(len(transitive), 1)
        self.assertIn('api.md', transitive)

    def test_transitive_dependents_multiple_levels(self):
        """Get transitive dependents (multiple levels)"""
        # arch -> api, web
        # api -> mobile
        self.tracker.register_dependency('arch.md', 'api.md')
        self.tracker.register_dependency('arch.md', 'web.md')
        self.tracker.register_dependency('api.md', 'mobile.md')

        transitive = self.tracker.get_transitive_dependents('arch.md')

        self.assertEqual(len(transitive), 3)
        self.assertIn('api.md', transitive)
        self.assertIn('web.md', transitive)
        self.assertIn('mobile.md', transitive)

    def test_validate_chain_all_stable(self):
        """Validation passes when all dependents stable"""
        self.tracker.register_dependency('arch.md', 'api.md')
        self.tracker.register_dependency('arch.md', 'web.md')

        self.tracker.set_document_status('arch.md', 'stable')
        self.tracker.set_document_status('api.md', 'stable')
        self.tracker.set_document_status('web.md', 'stable')

        validation = self.tracker.validate_promotion_chain('arch.md')

        self.assertTrue(validation['valid'])
        self.assertEqual(len(validation['issues']), 0)

    def test_validate_chain_unstable_dependents(self):
        """Validation fails when dependents not stable"""
        self.tracker.register_dependency('arch.md', 'api.md')

        self.tracker.set_document_status('arch.md', 'stable')
        self.tracker.set_document_status('api.md', 'draft')

        validation = self.tracker.validate_promotion_chain('arch.md')

        self.assertFalse(validation['valid'])
        self.assertGreater(len(validation['issues']), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
