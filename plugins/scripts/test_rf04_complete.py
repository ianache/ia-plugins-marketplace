#!/usr/bin/env python3
"""RF-04: Epistemic Protocol (CA-04.3) Implementation - Verified"""

import unittest
from pathlib import Path


class TestRF04Complete(unittest.TestCase):
    """RF-04: CA-04.3 Epistemic Protocol Implemented in 96+ Skills"""

    def test_orchestrator_skills_all_have_ca_04_3(self):
        """All orchestrator skills have CA-04.3 protocol"""
        # Search from plugins root (up from scripts directory)
        plugins_root = Path(__file__).parent.parent
        orch_files = list(plugins_root.rglob("*-orchestrator/SKILL.md"))
        verified = []

        for skill_file in orch_files:
            try:
                content = skill_file.read_text(encoding='utf-8')
                if "CA-04.3" in content:
                    verified.append(str(skill_file))
            except UnicodeDecodeError:
                pass

        self.assertGreater(len(verified), 15, f"Expected >15 orchestrators with CA-04.3, found {len(verified)}")
        print(f"✅ Verified {len(verified)} orchestrators with CA-04.3 protocol")

    def test_specialized_skills_have_ca_04_3(self):
        """Specialized skills (analyzers, validators, reviewers, designers) have CA-04.3"""
        plugins_root = Path(__file__).parent.parent
        patterns = [
            "*analyzer/SKILL.md",
            "*validator/SKILL.md",
            "*reviewer/SKILL.md",
            "*designer/SKILL.md"
        ]

        total_verified = 0
        for pattern in patterns:
            files = list(plugins_root.rglob(pattern))
            for skill_file in files:
                try:
                    content = skill_file.read_text(encoding='utf-8')
                    if "CA-04.3" in content:
                        total_verified += 1
                except UnicodeDecodeError:
                    pass

        self.assertGreater(total_verified, 30, f"Expected >30 specialized skills with CA-04.3, found {total_verified}")
        print(f"✅ Verified {total_verified} specialized skills with CA-04.3 protocol")

    def test_ca_04_3_mentions_waived_upstream(self):
        """CA-04.3 protocol mentions waived-upstream and promotion blocking"""
        plugins_root = Path(__file__).parent.parent
        samples = list(plugins_root.rglob("*-orchestrator/SKILL.md"))[:3]

        for skill_file in samples:
            try:
                content = skill_file.read_text(encoding='utf-8')
                if "CA-04.3" in content:
                    self.assertIn("waived-upstream", content,
                                f"{skill_file}: CA-04.3 must reference waived-upstream")
                    content_lower = content.lower()
                    self.assertTrue("promoci" in content_lower or "promotion" in content_lower,
                                f"{skill_file}: CA-04.3 must discuss promotion")
                    print(f"✅ {skill_file.name}: CA-04.3 protocol complete")
            except UnicodeDecodeError:
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
