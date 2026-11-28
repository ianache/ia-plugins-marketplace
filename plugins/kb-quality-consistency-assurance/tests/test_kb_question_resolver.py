"""Pruebas de contrato del skill kb-question-resolver (sin ejecutar el skill)."""
import re, sys, unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "kb-question-resolver"
REFS = SKILL / "references"


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return yaml.safe_load(m.group(1)) if m else None


class KbQuestionResolverContract(unittest.TestCase):
    def test_frontmatter_name_matches_folder(self):
        fm = frontmatter((SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(fm["name"], SKILL.name)
        self.assertIn("description", fm)
        self.assertTrue(fm["metadata"]["version"])

    def test_referenced_resources_exist(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for rel in re.findall(r"`((?:\.\./)*(?:references|scripts|templates)/[^`]+)`", text):
            self.assertTrue((SKILL / rel).resolve().exists(), rel)

    def test_impact_rules_referenced_are_defined(self):
        rules = (REFS / "impact-rules.md").read_text(encoding="utf-8")
        for rid in ("IMP-PROP-001", "IMP-CONT-001", "IMP-DUP-001", "IMP-STAT-001",
                    "IMP-STRU-001", "IMP-VER-001", "IMP-LOG-001", "IMP-PUB-001"):
            self.assertIn(rid, rules)

    def test_verdicts_are_consistent_across_documents(self):
        contract = (REFS / "contract.md").read_text(encoding="utf-8")
        rules = (REFS / "impact-rules.md").read_text(encoding="utf-8")
        for verdict in ("READY_FOR_APPROVAL", "CONDITIONAL", "NOT_READY", "UNCERTAIN"):
            self.assertIn(verdict, contract)
            self.assertIn(verdict, rules)

    def test_contract_yaml_examples_parse(self):
        text = (REFS / "contract.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```yaml\n(.*?)```", text, re.S)
        self.assertGreaterEqual(len(blocks), 5)
        for b in blocks:
            self.assertIsInstance(yaml.safe_load(b), dict)

    def test_hil_never_defaults_to_approved(self):
        contract = (REFS / "contract.md").read_text(encoding="utf-8")
        self.assertIn("approved: false", contract)
        self.assertNotIn("approved: true", contract.split("## `answer-impact-report.md`")[0].split("answer-hil.yaml`")[0])

    def test_outputs_stay_under_run_root(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(".comsatel/kb-quality-consistency-assurance/runs/<run_id>/", text)
        self.assertIsNone(re.search(r"(^|[^.\w])comsatel/kb-qca", text))

    def test_orchestrator_declares_question_response_mode(self):
        o = (ROOT / "skills" / "kb-quality-orchestrator" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("question-response", o)
        self.assertIn("HIL 1", o)
        self.assertIn("HIL 2", o)


class VersionConsistency(unittest.TestCase):
    def test_plugin_manifests_and_readme_agree(self):
        import json
        pv = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        cv = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        readme = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(pv, cv)
        self.assertIn("v" + pv, readme)
        self.assertIn("## [" + pv + "]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_skill_version_files_match_metadata(self):
        for sm in (ROOT / "skills").glob("*/SKILL.md"):
            meta = re.search(r'version: "([^"]+)"', sm.read_text(encoding="utf-8")).group(1)
            vf = sm.parent / "VERSION"
            self.assertTrue(vf.exists(), vf)
            self.assertEqual(vf.read_text(encoding="utf-8").strip(), meta, sm.parent.name)

    def test_readme_lists_every_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        count = len(list((ROOT / "skills").glob("*/SKILL.md")))
        self.assertIn(f"**{count} skills:**", readme)


if __name__ == "__main__":
    unittest.main()
