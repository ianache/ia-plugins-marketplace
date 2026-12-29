"""Guardas de paridad: el paquete debe conservar las funciones de gates que usan los plugins del lote."""
import ast
import unittest
from pathlib import Path

from iap_kbm_core import run_core

POSTMAN_COPY = Path(__file__).resolve().parents[3] / "postman-test-automation/scripts/run_core.py"


def _defs(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    return {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


class ParityGatesTests(unittest.TestCase):
    def test_waived_upstream_is_detected_in_frontmatter(self):
        doc = b"---\ntype: BR\nx-condition: waived-upstream\n---\nbody\n"
        self.assertIsNotNone(run_core._WAIVED_RE.search(doc))
        self.assertTrue(callable(run_core._waived_upstream_of))

    def test_gate_evidence_path_command_is_registered(self):
        self.assertIn("gate-evidence-path", run_core.COMMANDS)
        self.assertTrue(callable(run_core.gate_evidence_dir))

    def test_strict_gate_evidence_is_read_by_spec_key(self):
        src = Path(run_core.__file__).read_text(encoding="utf-8")
        self.assertIn("strict_gate_evidence", src)

    @unittest.skipUnless(POSTMAN_COPY.is_file(), "copia local de postman ya retirada (tarea 3)")
    def test_package_contains_every_definition_of_postman_copy(self):
        missing = _defs(POSTMAN_COPY) - _defs(run_core.__file__)
        self.assertEqual(missing, set(), "el paquete pierde funciones que sí tenía la copia local")


if __name__ == "__main__":
    unittest.main()
