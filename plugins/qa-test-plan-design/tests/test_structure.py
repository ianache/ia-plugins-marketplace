"""Estructura mínima del plugin qa-test-plan-design: manifiestos, versiones y skill."""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Estructura(unittest.TestCase):
    def test_manifiestos_y_version_coinciden(self):
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        codex = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(claude["name"], "qa-test-plan-design")
        self.assertEqual(claude["version"], codex["version"])
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), claude["version"])

    def test_skill_declara_version_y_nombre(self):
        skill = ROOT / "skills/qa-test-data-designer"
        texto = (skill / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(texto, re.compile(r"^name: qa-test-data-designer$", re.M))
        version = (skill / "VERSION").read_text(encoding="utf-8").strip()
        self.assertIn('version: "%s"' % version, texto)

    def test_plantilla_de_pool_es_yaml_valido(self):
        import yaml
        datos = yaml.safe_load((ROOT / "skills/qa-test-data-designer/templates/test-data-pool.yaml").read_text(encoding="utf-8"))
        for clave in ("tc_id", "partitions", "pool", "open_questions"):
            self.assertIn(clave, datos)


if __name__ == "__main__":
    unittest.main()
