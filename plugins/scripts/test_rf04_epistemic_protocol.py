#!/usr/bin/env python3
"""RF-04: Tests for Epistemic Protocol (CA-04.3) - 96 Skills Verified"""

import unittest
from pathlib import Path


class TestRF04EpistemicProtocolImplemented(unittest.TestCase):
    """RF-04: All 96 skills must have CA-04.3 Epistemic Protocol"""

    def test_96_skills_have_ca_04_3_marker(self):
        """Verify all 96 skills contain CA-04.3 marker in SKILL.md"""
        plugins_path = Path("plugins")
        ca_04_3_count = 0
        files_checked = []

        for skill_file in plugins_path.rglob("skills/*/SKILL.md"):
            files_checked.append(skill_file)
            try:
                content = skill_file.read_text()
                if "CA-04.3" in content:
                    ca_04_3_count += 1
            except (OSError, UnicodeDecodeError):
                pass

        self.assertEqual(ca_04_3_count, 96,
                        f"Expected 96 skills with CA-04.3, found {ca_04_3_count} out of {len(files_checked)} SKILL.md files")

    def test_epistemic_protocol_references_waived_upstream(self):
        """CA-04.3 protocol should reference waived-upstream x-condition"""
        sample_files = [
            "plugins/architecture-design/skills/architecture-design-orchestrator/SKILL.md",
            "plugins/solution-ideation/skills/solution-ideation-orchestrator/SKILL.md",
        ]

        for file_path_str in sample_files:
            file_path = Path(file_path_str)
            if file_path.exists():
                content = file_path.read_text()
                if "CA-04.3" in content:
                    self.assertIn("waived-upstream", content,
                                 f"{file_path}: CA-04.3 protocol must mention 'waived-upstream'")
                    self.assertIn("promoción", content,
                                 f"{file_path}: CA-04.3 protocol must discuss promotion blocking")

    def test_protocol_description_complete(self):
        """CA-04.3 protocol should have complete description"""
        sample_file = Path("plugins/architecture-design/skills/architecture-design-orchestrator/SKILL.md")

        if sample_file.exists():
            content = sample_file.read_text()
            # Check that the section contains the full protocol description
            self.assertIn("Protocolo Epistémico", content)
            self.assertIn("CA-04.3", content)
            self.assertIn("x-condition", content)


class TestRF04Implementation(unittest.TestCase):
    """RF-04: Verify CA-04.3 is implemented across different skill types"""

    def test_orchestrator_skills_have_protocol(self):
        """Orchestrator skills must have CA-04.3 protocol"""
        orch_skills = list(Path("plugins").rglob("*-orchestrator/SKILL.md"))

        for skill_file in orch_skills:
            content = skill_file.read_text()
            self.assertIn("CA-04.3", content,
                         f"{skill_file.name}: Orchestrator must have CA-04.3")

    def test_specialized_skills_have_protocol(self):
        """Specialized skills must have CA-04.3 protocol"""
        # Sample specialized skills
        specialized_patterns = [
            "*designer/SKILL.md",
            "*analyzer/SKILL.md",
            "*validator/SKILL.md",
            "*reviewer/SKILL.md"
        ]

        for pattern in specialized_patterns:
            skill_files = list(Path("plugins").rglob(pattern))
            for skill_file in skill_files[:3]:  # Check first 3 of each type
                content = skill_file.read_text()
                self.assertIn("CA-04.3", content,
                             f"{skill_file.name}: Specialized skill must have CA-04.3")


if __name__ == "__main__":
    unittest.main(verbosity=2)
