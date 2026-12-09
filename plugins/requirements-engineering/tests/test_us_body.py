import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("us_body", ROOT / "scripts" / "us_body.py")
us_body = importlib.util.module_from_spec(spec)
sys.modules["us_body"] = us_body
spec.loader.exec_module(us_body)

FRONT = """---
type: {type}
id: "{id}"
title: "Doc {id}"
description: "Documento de prueba"
version: "0.1.0"
status: draft
owner: "team:test"
classification: internal
tags: [requirements]
{extra}---
"""

STORY_BODY = """
# Historia

## Historia de usuario
Como **BI Analyst**, quiero consultar algo.

## Reglas y precondiciones
{rules}

## Criterios de aceptación
{criteria}

## Dependencias y trazabilidad
{deps}
"""


def write(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def doc(root, rel, doc_id, doc_type="BR"):
    write(root, rel, FRONT.format(type=doc_type, id=doc_id, extra="") + "\n# Doc\n")


def story(root, sid, related=(), rules="- Regla simple.", criteria="- **CA-1.** Dado X, cuando Y, entonces Z.",
          deps="- Sin dependencias.", extra_front=""):
    rel_line = "related: [" + ", ".join(related) + "]\n" if related else ""
    text = FRONT.format(type="US", id=sid, extra=rel_line + extra_front) + STORY_BODY.format(
        rules=rules, criteria=criteria, deps=deps)
    write(root, f"requirements/context-packs/user-stories/{sid}.md", text)


class UsBodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        doc(self.root, "business/rules/BR-001.md", "BR-001")

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self):
        return us_body.check(self.root)

    def test_valid_story_has_no_findings(self):
        story(self.root, "RCP-001-US-001",
              rules="**Definiciones:**\n- Coincide: igual dentro de tolerancia.\n\n- Regla según [BR-001](../../../business/rules/BR-001.md).")
        errors, warnings, n = self.run_check()
        self.assertEqual((errors, warnings, n), ([], [], 1))

    def test_circular_dependency_is_error(self):
        story(self.root, "RCP-001-US-001", related=["RCP-001-US-002"], deps="- Depende de RCP-001-US-002.")
        story(self.root, "RCP-001-US-002", related=["RCP-001-US-001"], deps="- Depende de RCP-001-US-001.")
        errors, _, _ = self.run_check()
        self.assertTrue(any("circulares" in e for e in errors), errors)

    def test_related_missing_dependency_is_error(self):
        story(self.root, "RCP-001-US-001")
        story(self.root, "RCP-001-US-002", deps="- Depende de RCP-001-US-001.")
        errors, _, _ = self.run_check()
        self.assertTrue(any("'related' no incluye la dependencia RCP-001-US-001" in e for e in errors), errors)

    def test_dependency_not_in_workspace_is_error(self):
        story(self.root, "RCP-001-US-002", related=["RCP-001-US-099"], deps="- Depende de RCP-001-US-099.")
        errors, _, _ = self.run_check()
        self.assertTrue(any("no existe en el workspace" in e for e in errors), errors)

    def test_broken_link_is_error(self):
        story(self.root, "RCP-001-US-001", rules="- Ver [BR-009](../../../business/rules/BR-009.md).")
        errors, _, _ = self.run_check()
        self.assertTrue(any("enlace roto" in e for e in errors), errors)

    def test_absolute_and_external_links_are_errors(self):
        story(self.root, "RCP-001-US-001", rules="- Ver [BR-001](/business/rules/BR-001.md) y [web](https://example.com).")
        errors, _, _ = self.run_check()
        self.assertEqual(sum("absoluto o externo" in e for e in errors), 2, errors)

    def test_link_leaving_kb_is_error(self):
        story(self.root, "RCP-001-US-001", rules="- Ver [fuera](../../../../../otra/BR-001.md).")
        errors, _, _ = self.run_check()
        self.assertTrue(any("sale de la KB" in e for e in errors), errors)

    def test_id_without_link_is_error(self):
        story(self.root, "RCP-001-US-001", rules="- Regla según BR-001.")
        errors, _, _ = self.run_check()
        self.assertTrue(any("cita BR-001 sin enlace" in e for e in errors), errors)

    def test_unknown_id_is_warning_not_error(self):
        story(self.root, "RCP-001-US-001", rules="- Pendiente de BRISK-02.")
        errors, warnings, _ = self.run_check()
        self.assertEqual(errors, [])
        self.assertTrue(any("BRISK-02" in w for w in warnings), warnings)

    def test_ambiguous_term_without_definition_is_warning(self):
        story(self.root, "RCP-001-US-001", criteria="- **CA-1.** Entonces la definición queda completa.")
        errors, warnings, _ = self.run_check()
        self.assertEqual(errors, [])
        self.assertTrue(any("'completa'" in w for w in warnings), warnings)

    def test_ambiguous_term_defined_in_block_is_clean(self):
        story(self.root, "RCP-001-US-001",
              rules="**Definiciones:**\n- Completa: todos los campos de IMD-001 presentes.\n\n- Regla.",
              criteria="- **CA-1.** Entonces la definición queda completa.")
        errors, warnings, _ = self.run_check()
        self.assertFalse(any("'completa'" in w for w in warnings), warnings)


if __name__ == "__main__":
    unittest.main()
