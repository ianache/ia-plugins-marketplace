#!/usr/bin/env python3
"""Tests for resolution guidance feature"""

import unittest
from resolution_guidance import get_resolution_guidance, format_error_with_guidance, validate_with_guidance


class TestResolutionGuidance(unittest.TestCase):
    """Test resolution guidance for empty sections"""

    def test_get_guidance_for_known_section(self):
        """Known sections have guidance"""
        guidance = get_resolution_guidance("Criterios de Aceptación")

        self.assertIn('description', guidance)
        self.assertIn('examples', guidance)
        self.assertIn('dependencies', guidance)
        self.assertIn('how_to_fix', guidance)
        self.assertGreater(len(guidance['examples']), 0)

    def test_get_guidance_for_unknown_section(self):
        """Unknown sections get generic guidance"""
        guidance = get_resolution_guidance("Unknown Section")

        self.assertIn('description', guidance)
        self.assertIn('examples', guidance)
        self.assertEqual(len(guidance['examples']), 2)  # Generic examples

    def test_format_empty_section_error(self):
        """Formats empty section error with guidance"""
        message = format_error_with_guidance("Criterios de Aceptación", "empty")

        self.assertIn("Empty section detected", message)
        self.assertIn("Criterios de Aceptación", message)
        self.assertIn("Examples:", message)
        self.assertIn("Next step:", message)

    def test_format_tbd_error(self):
        """Formats TBD error with guidance"""
        message = format_error_with_guidance("Implementación", "tbd")

        self.assertIn("TBD placeholder", message)
        self.assertIn("Implementación", message)

    def test_validate_detects_empty_sections(self):
        """Validation detects empty sections"""
        doc = """# Document

## Section1

## Section2

Content here."""

        errors = validate_with_guidance(doc)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['error_type'], 'empty')
        self.assertEqual(errors[0]['section'], 'Section1')

    def test_validate_detects_tbd(self):
        """Validation detects TBD markers"""
        doc = """# Document

## Implementation

TBD - To be determined later"""

        errors = validate_with_guidance(doc)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['error_type'], 'tbd')

    def test_validate_detects_todo(self):
        """Validation detects TODO markers"""
        doc = """# Document

## Tasks

TODO - Implement feature"""

        errors = validate_with_guidance(doc)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['error_type'], 'todo')

    def test_validate_accepts_complete_doc(self):
        """Complete documents pass validation"""
        doc = """# Document

## Overview

Complete overview section.

## Implementation

Full implementation details here.

## Testing

Comprehensive test strategy."""

        errors = validate_with_guidance(doc)
        self.assertEqual(len(errors), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
