"""Prueba de formato común: todo run creado por los plugins del lote tiene el mismo conjunto de archivos."""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

import yaml

PLUGINS = Path(__file__).resolve().parents[2]
COMMON = {"run.yaml", "plan.yaml", "ledger.yaml", "gates.yaml", "events.jsonl", "tasks", "gates"}
CASES = {
    "postman-test-automation": (["init", "--scenario", "greenfield", "--microservice", "svc"],
                                "skills/postman-automation-orchestrator/scripts/conductor.py", "scripts/workflow.py"),
    "infra-architecture-design": (["init", "--mode", "greenfield"], None, "skills/infrastructure-orchestrator/scripts/workflow.py"),
    "mobile-application-design": (["init", "--scenario", "greenfield"], None, "scripts/workflow.py"),
    "web-platform-design": (["init", "--scenario", "greenfield"], None, "scripts/workflow.py"),
    "ux-ui-design": (["init", "--scenario", "greenfield"], None, "scripts/workflow.py"),
}


class RunFormatCommonTests(unittest.TestCase):
    def test_every_plugin_run_has_the_common_files_and_plugin_name(self):
        for plugin, (args, _, wf) in CASES.items():
            with self.subTest(plugin=plugin), tempfile.TemporaryDirectory() as ws:
                script = PLUGINS / plugin / wf
                p = subprocess.run([sys.executable, str(script), *args, "--run-id", "fmt", "--workspace", ws],
                                   capture_output=True, text=True, encoding="utf-8", timeout=60)
                self.assertEqual(p.returncode, 0, p.stderr)
                run = Path(ws) / ".iap_kbm" / plugin / "runs" / "fmt"
                self.assertTrue(COMMON <= set(os.listdir(run)), sorted(os.listdir(run)))
                meta = yaml.safe_load((run / "run.yaml").read_text(encoding="utf-8"))
                self.assertEqual(meta["plugin"], plugin)
                self.assertEqual(meta["schema_version"], "1.0.0")


if __name__ == "__main__":
    unittest.main()
