#!/usr/bin/env python3
"""RF-03: Behavioral tests for orchestration gates (complete, approve-gate, check --ci)
CA-03.1: cmd_complete validates outputs before DONE
CA-03.2: cmd_approve validates artifacts before promotion
CA-03.3: cmd_check --ci detects SHA256 drift
"""

import unittest
import tempfile
import hashlib
from pathlib import Path
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from iap_kbm_core.okf_promote import okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift
from iap_kbm_core.validate_okf import validate_okf_file


class TestCA031CompleteValidatesOutputs(unittest.TestCase):
    """CA-03.1: cmd_complete validates OKF documents before marking DONE

    This validates that cmd_complete (which calls validate_okf_file on outputs)
    properly rejects invalid documents before moving task to DONE state.
    """

    def test_okf_check_promotable_rejects_has_assumptions_condition(self):
        """okf_check_promotable rejects documents with x-condition: has-assumptions"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: has-assumptions\nsources:\n  - resource: test\n---\n# Content\nStory.")
            with self.assertRaises(ValueError) as ctx:
                okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertIn("has-assumptions", str(ctx.exception))

    def test_okf_check_promotable_rejects_todo_markers(self):
        """okf_check_promotable rejects documents with TODO markers"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nsources:\n  - resource: test\n---\n## Criteria\n- TODO: define this")
            with self.assertRaises(ValueError) as ctx:
                okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertIn("TODO", str(ctx.exception).upper())

    def test_okf_check_promotable_accepts_clean_document(self):
        """okf_check_promotable accepts clean documents ready for promotion"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Create stable source first
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource content.")
            # Create document that references stable source
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Historia\n\nComplete document.")
            is_promo, errs = okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertTrue(is_promo, f"Expected promotable document, got errors: {errs}")
            self.assertEqual(len(errs), 0)


class TestCA032ApproveValidatesArtifacts(unittest.TestCase):
    """CA-03.2: cmd_approve validates artifacts before promotion"""

    def test_okf_check_promotable_blocks_has_assumptions(self):
        """okf_check_promotable rejects documents with has-assumptions condition"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: has-assumptions\nsources:\n  - resource: source.md\n---\n# Content")
            with self.assertRaises(ValueError) as ctx:
                okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertIn("has-assumptions", str(ctx.exception))

    def test_okf_check_promotable_blocks_incomplete_condition(self):
        """okf_check_promotable rejects documents with incomplete condition"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: incomplete\nsources:\n  - resource: source.md\n---\n# Content")
            with self.assertRaises(ValueError) as ctx:
                okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertIn("incomplete", str(ctx.exception))

    def test_okf_check_promotable_blocks_todo_markers(self):
        """okf_check_promotable rejects documents with TODO/TBD"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nsources:\n  - resource: source.md\n---\n# Content\n\nTODO: define")
            with self.assertRaises(ValueError) as ctx:
                okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertIn("TODO", str(ctx.exception).upper())

    def test_okf_promote_records_sha256_hash(self):
        """okf_promote records SHA256 hash of promoted artifacts"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Create stable source
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource content.")
            # Create clean document
            doc = tmp_path / "us.md"
            content = "---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Historia\n\nComplete."
            doc.write_text(content)

            # Promote it
            recs = okf_promote(str(tmp_path), [str(doc)])

            # Verify record contains hash
            self.assertEqual(len(recs), 1)
            self.assertIn('sha256', recs[0])
            self.assertIn('path', recs[0])

            # Verify SHA256 is correct (after promotion, status becomes stable)
            expected_sha = hashlib.sha256(doc.read_bytes()).hexdigest()
            self.assertEqual(recs[0]['sha256'], expected_sha)

    def test_okf_promote_sets_status_stable(self):
        """okf_promote sets document status to stable"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Create stable source
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            # Create document
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Content")

            okf_promote(str(tmp_path), [str(doc)])

            typ, status = okf_meta(doc)
            self.assertEqual(status, "stable", "Document should be promoted to stable")


class TestCA033CheckCIDrift(unittest.TestCase):
    """CA-03.3: cmd_check --ci detects SHA256 drift in stable artifacts"""

    def test_okf_drift_detects_modified_content(self):
        """okf_drift detects when artifact content has changed"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Create stable source
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            # Create document
            doc = tmp_path / "us.md"
            original_content = "---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Content\n\nOriginal"
            doc.write_text(original_content)

            # Promote with original hash
            recs = okf_promote(str(tmp_path), [str(doc)])
            original_sha = recs[0]['sha256']

            # Modify content (bypassing okf_promote validation)
            doc.write_text("---\ntype: US\nstatus: stable\nx-condition: null\nsources:\n  - resource: source.md\n---\n# Content\n\nModified")

            # Detect drift - okf_drift returns list of string paths where drift was detected
            drift_paths = okf_drift(str(tmp_path), recs)
            self.assertTrue(len(drift_paths) > 0, "Drift should be detected when content changes")
            # okf_drift returns list of strings (paths relative to workspace)
            self.assertIsInstance(drift_paths[0], str)
            # Path should reference our document
            self.assertTrue('us.md' in drift_paths[0] or str(doc) in drift_paths[0])

    def test_okf_drift_accepts_unchanged_content(self):
        """okf_drift does not report drift for unchanged artifacts"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Create stable source
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            # Create document
            doc = tmp_path / "us.md"
            content = "---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Content\n\nStable"
            doc.write_text(content)

            # Promote
            recs = okf_promote(str(tmp_path), [str(doc)])

            # Check drift (should be none since content hasn't changed)
            drift_paths = okf_drift(str(tmp_path), recs)
            self.assertEqual(len(drift_paths), 0, "No drift should be detected for unchanged content")


class TestRF03FunctionalIntegration(unittest.TestCase):
    """Integration: RF-03 requirements work together end-to-end"""

    def test_complete_workflow_prepare_approve_check(self):
        """Complete workflow: prepare document → validate → promote → check drift"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            # 1. Create stable source
            source = tmp_path / "source.md"
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource content.")

            # 2. Create document
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Historia\n\nComplete document ready for approval.")

            # 3. Validate (CA-03.1 behavior)
            errs = validate_okf_file(str(doc), strict_kb=False)
            critical = [e for e in errs if "critical" in str(e).lower()]
            self.assertEqual(len(critical), 0, "Document should pass validation")

            # 4. Check if promotable (CA-03.2 behavior)
            is_promo, check_errs = okf_check_promotable(str(tmp_path), str(doc), force=False)
            self.assertTrue(is_promo, f"Document should be promotable: {check_errs}")

            # 5. Promote and record hash (CA-03.2 behavior)
            recs = okf_promote(str(tmp_path), [str(doc)])
            self.assertEqual(len(recs), 1, "Should promote one artifact")
            self.assertIn('sha256', recs[0])

            # 6. Check drift (CA-03.3 behavior)
            drift = okf_drift(str(tmp_path), recs)
            self.assertEqual(len(drift), 0, "Should detect no drift in unchanged document")

            # 7. Verify status is stable
            typ, status = okf_meta(doc)
            self.assertEqual(status, "stable", "Document should be stable after promotion")


if __name__ == "__main__":
    unittest.main(verbosity=2)
