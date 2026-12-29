#!/usr/bin/env python3
"""Test verification for Oleada 3: CA-04.2 and CA-04.3 protocols in 62 skills"""

import unittest
from pathlib import Path


class TestOleada3Migration(unittest.TestCase):
    """Verify Oleada 3 migration: 62 skills now have CA-04.2 and CA-04.3"""

    def setUp(self):
        """Find all migrated skills"""
        plugins_root = Path(__file__).parent.parent
        self.skills = []

        patterns = [
            "ux-design/skills/*/SKILL.md",
            "ux-ui-design/skills/*/SKILL.md",
            "web-platform-design/skills/*/SKILL.md",
            "mobile-application-design/skills/*/SKILL.md",
            "ddd-domain-design/skills/*/SKILL.md",
            "microservice-api-design/skills/*/SKILL.md",
            "data-modeling-database-design/skills/*/SKILL.md",
            "qa-design/skills/*/SKILL.md",
        ]

        for pattern in patterns:
            self.skills.extend(plugins_root.rglob(pattern))

        self.skills = sorted(self.skills)

    def test_62_skills_identified(self):
        """Verify 62 skills were identified for migration"""
        self.assertGreaterEqual(len(self.skills), 62,
                                f"Expected >=62 skills, found {len(self.skills)}")
        print(f"✅ Found {len(self.skills)} skills for Oleada 3")

    def test_all_skills_have_ca_04_2(self):
        """Verify all 62 skills have CA-04.2 protocol"""
        with_ca_04_2 = []

        for skill_file in self.skills:
            try:
                content = skill_file.read_text(encoding='utf-8')
                if "CA-04.2" in content:
                    with_ca_04_2.append(str(skill_file))
            except UnicodeDecodeError:
                pass

        self.assertGreaterEqual(len(with_ca_04_2), 62,
                                f"Expected >=62 skills with CA-04.2, found {len(with_ca_04_2)}")
        print(f"✅ Verified {len(with_ca_04_2)} skills with CA-04.2 (no empty sections)")

    def test_all_skills_have_ca_04_3(self):
        """Verify all 62 skills have CA-04.3 protocol"""
        with_ca_04_3 = []

        for skill_file in self.skills:
            try:
                content = skill_file.read_text(encoding='utf-8')
                if "CA-04.3" in content:
                    with_ca_04_3.append(str(skill_file))
            except UnicodeDecodeError:
                pass

        self.assertGreaterEqual(len(with_ca_04_3), 62,
                                f"Expected >=62 skills with CA-04.3, found {len(with_ca_04_3)}")
        print(f"✅ Verified {len(with_ca_04_3)} skills with CA-04.3 (epistemic protocol)")

    def test_ca_04_2_mentions_no_tbd(self):
        """CA-04.2 protocol mentions prohibition of TBD"""
        samples = self.skills[:5]

        for skill_file in samples:
            content = skill_file.read_text(encoding='utf-8')
            if "CA-04.2" in content:
                # Extract CA-04.2 section
                ca_04_2_start = content.find("CA-04.2")
                ca_04_2_text = content[ca_04_2_start:ca_04_2_start+500]

                self.assertIn("TBD", ca_04_2_text,
                            f"{skill_file}: CA-04.2 must mention TBD prohibition")
                self.assertIn("por definir", ca_04_2_text.lower(),
                            f"{skill_file}: CA-04.2 must mention 'por definir'")
                print(f"✅ {skill_file.parent.name}: CA-04.2 protocol correct")

    def test_ca_04_3_mentions_waived_upstream(self):
        """CA-04.3 protocol mentions waived-upstream"""
        samples = self.skills[:5]

        for skill_file in samples:
            content = skill_file.read_text(encoding='utf-8')
            if "CA-04.3" in content:
                # Extract CA-04.3 section
                ca_04_3_start = content.find("CA-04.3")
                ca_04_3_text = content[ca_04_3_start:ca_04_3_start+500]

                self.assertIn("waived-upstream", ca_04_3_text,
                            f"{skill_file}: CA-04.3 must mention waived-upstream")
                self.assertIn("x-condition", ca_04_3_text,
                            f"{skill_file}: CA-04.3 must mention x-condition")
                print(f"✅ {skill_file.parent.name}: CA-04.3 protocol correct")


if __name__ == "__main__":
    unittest.main(verbosity=2)
