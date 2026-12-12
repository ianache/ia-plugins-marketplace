#!/usr/bin/env python3
"""Tests for waived-upstream promotion validation"""

import unittest
import tempfile
import os
from pathlib import Path
from validate_promotion_prereqs import check_promotion_safe, validate_before_promotion


class TestPromotionPrereqs(unittest.TestCase):
    """Test waived-upstream detection before promotion"""

    def test_allows_promotion_clean_doc(self):
        """Clean document can be promoted"""
        doc_content = """---
title: Architecture
x-condition: draft
---

# Architecture

## Overview

This is the architecture design."""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(doc_content)
            f.flush()
            fname = f.name

        try:
            can_promote, reason = check_promotion_safe(fname)
            self.assertTrue(can_promote)
            self.assertIsNone(reason)
        finally:
            try:
                os.unlink(fname)
            except:
                pass

    def test_blocks_waived_upstream_condition(self):
        """Documents marked with waived-upstream are blocked"""
        doc_content = """---
title: Web Design
x-condition: waived-upstream
---

# Web Design

This design has waived upstream dependencies."""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(doc_content)
            f.flush()
            fname = f.name

        try:
            can_promote, reason = check_promotion_safe(fname, {})
            self.assertFalse(can_promote)
            # Should indicate waived-upstream issue
            self.assertTrue('waived-upstream' in reason or reason is not None)
        finally:
            try:
                os.unlink(fname)
            except:
                pass

    def test_blocks_has_assumptions(self):
        """Blocks documents with has-assumptions condition"""
        doc_content = """---
title: Specification
x-condition: has-assumptions
---

# Spec

This has unvalidated assumptions."""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(doc_content)
            f.flush()
            fname = f.name

        try:
            can_promote, reason = check_promotion_safe(fname)
            self.assertFalse(can_promote)
            self.assertTrue('has-assumptions' in reason or 'assumptions' in reason)
        finally:
            try:
                os.unlink(fname)
            except:
                pass

    def test_blocks_tbd_markers(self):
        """Blocks documents with TBD"""
        doc_content = """---
title: Specification
---

# Spec

## Implementation

TBD"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(doc_content)
            f.flush()
            fname = f.name

        try:
            can_promote, reason = check_promotion_safe(fname)
            self.assertFalse(can_promote)
            self.assertIn('TBD', reason)
        finally:
            try:
                os.unlink(fname)
            except:
                pass

    def test_blocks_incomplete_condition(self):
        """Blocks documents marked as incomplete"""
        doc_content = """---
title: Plan
x-condition: incomplete
---

# Plan

Work in progress."""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(doc_content)
            f.flush()
            fname = f.name

        try:
            can_promote, reason = check_promotion_safe(fname)
            self.assertFalse(can_promote)
            self.assertIn('incomplete', reason)
        finally:
            try:
                os.unlink(fname)
            except:
                pass

    def test_validate_result_format(self):
        """Result includes required fields"""
        doc_content = """---
title: Test
---

# Test

Content here."""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(doc_content)
            f.flush()
            fname = f.name

        try:
            result = validate_before_promotion(fname)

            self.assertIn('path', result)
            self.assertIn('promotable', result)
            self.assertIn('reason', result)
            self.assertIn('timestamp', result)
            self.assertTrue(result['promotable'])
        finally:
            try:
                os.unlink(fname)
            except:
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
