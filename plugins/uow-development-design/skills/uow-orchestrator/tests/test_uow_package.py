"""Pruebas del manifiesto uow-package.yaml v2: bloque execution derivado de UCM y UAP, y verificación fail-closed."""
import copy, sys, tempfile, unittest
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "scripts"))
import yaml  # noqa: E402
import uow_package as up  # noqa: E402


def _doc(tipo, doc_id, extra):
    fm = {"type": tipo, "id": doc_id, **extra}
    return "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True) + "---\n# " + doc_id + "\n"


class PaqueteBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "uows"
        carpeta = self.root / "UOW-001"
        carpeta.mkdir(parents=True)
        self.docs = {
            "UOW-001.md": _doc("UOW", "UOW-001", {"scope_state": "READY_FOR_ASSIGNMENT"}),
            "UCB-001.md": _doc("UCB", "UCB-001", {"uow_ref": "UOW-001"}),
            "UCM-001.md": _doc("UCM", "UCM-001", {
                "uow_ref": "UOW-001",
                "repository": {"project": "devportal", "target_branch": "develop",
                               "source_ref": "develop", "source_commit": "a1b2c3d"},
                "allowed_paths": ["codebase/src/swci/**"],
                "forbidden_paths": ["codebase/src/security/**"],
            }),
            "UAP-001.md": _doc("UAP", "UAP-001", {
                "uow_ref": "UOW-001", "profile": "claude-code-superpowers",
                "stop_conditions": ["contrato ambiguo"],
                "deviation_protocol": {"escalate_to": "persona:lider", "record_in": "issue"},
                "definition_of_done": [{"id": "DOD-1", "check": "tests verdes", "verify": "mvn test"}],
            }),
            "UWR-001.md": _doc("UWR", "UWR-001", {"uow_ref": "UOW-001"}),
        }
        for nombre, texto in self.docs.items():
            (carpeta / nombre).write_text(texto, encoding="utf8")
        self.carpeta = carpeta

    def _manifiesto(self):
        return yaml.safe_load((self.carpeta / "uow-package.yaml").read_text(encoding="utf8"))

    def _escribir_manifiesto(self, m):
        (self.carpeta / "uow-package.yaml").write_text(yaml.safe_dump(m, sort_keys=False, allow_unicode=True), encoding="utf8")


class BuildYVerify(PaqueteBase):
    def test_build_genera_manifiesto_v2_con_bloque_execution(self):
        up.build(self.root, "UOW-001")
        m = self._manifiesto()
        self.assertEqual(m["manifest_version"], 2)
        ex = m["execution"]
        self.assertEqual(ex["repository"]["target_branch"], "develop")
        self.assertEqual(ex["repository"]["source_commit"], "a1b2c3d")
        self.assertEqual(ex["allowed_paths"], ["codebase/src/swci/**"])
        self.assertEqual(ex["forbidden_paths"], ["codebase/src/security/**"])
        self.assertEqual(ex["plugins_required"], ["superpowers"])
        self.assertEqual(ex["entrypoint"]["id"], "UAP-001")
        self.assertEqual(ex["entrypoint"]["path"], "UAP-001.md")
        self.assertEqual(ex["deviation_protocol"]["escalate_to"], "persona:lider")

    def test_verify_valida_paquete_recien_construido(self):
        up.build(self.root, "UOW-001")
        r = up.verify(self.root, "UOW-001")
        self.assertTrue(r["valid"])
        self.assertTrue(r["digest_valido"])
        self.assertTrue(r["execution_valido"])

    def test_manipular_bloque_execution_invalida_el_paquete(self):
        up.build(self.root, "UOW-001")
        m = self._manifiesto()
        m["execution"]["repository"]["target_branch"] = "main"
        self._escribir_manifiesto(m)
        r = up.verify(self.root, "UOW-001")
        self.assertFalse(r["valid"])
        self.assertFalse(r["execution_valido"])
        self.assertTrue(r["digest_valido"])

    def test_cambiar_ucm_invalida_digest_y_execution(self):
        up.build(self.root, "UOW-001")
        ucm = self.carpeta / "UCM-001.md"
        ucm.write_text(ucm.read_text(encoding="utf8").replace("codebase/src/swci/**", "codebase/**"), encoding="utf8")
        r = up.verify(self.root, "UOW-001")
        self.assertFalse(r["valid"])
        self.assertFalse(r["digest_valido"])

    def test_manifiesto_v1_falla_cerrado(self):
        up.build(self.root, "UOW-001")
        m = self._manifiesto()
        m = copy.deepcopy(m)
        m.pop("execution")
        m.pop("manifest_version")
        self._escribir_manifiesto(m)
        r = up.verify(self.root, "UOW-001")
        self.assertFalse(r["valid"])
        self.assertIn("regenerar", r["motivo"])


class ErroresDeConstruccion(PaqueteBase):
    def test_ucm_sin_target_branch_no_construye(self):
        self.docs["UCM-001.md"] = _doc("UCM", "UCM-001", {
            "uow_ref": "UOW-001",
            "repository": {"project": "devportal", "source_commit": "a1b2c3d"},
        })
        (self.carpeta / "UCM-001.md").write_text(self.docs["UCM-001.md"], encoding="utf8")
        with self.assertRaisesRegex(ValueError, "target_branch"):
            up.build(self.root, "UOW-001")

    def test_perfil_desconocido_no_construye(self):
        self.docs["UAP-001.md"] = _doc("UAP", "UAP-001", {"uow_ref": "UOW-001", "profile": "otro-agente"})
        (self.carpeta / "UAP-001.md").write_text(self.docs["UAP-001.md"], encoding="utf8")
        with self.assertRaisesRegex(ValueError, "perfil"):
            up.build(self.root, "UOW-001")


if __name__ == "__main__":
    unittest.main()
