"""Contrato común de run (iap_kbm_core) para web-platform-design."""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

import yaml

WF = str(Path(__file__).resolve().parents[1] / "scripts" / "workflow.py")
COMMON = {"run.yaml", "plan.yaml", "ledger.yaml", "gates.yaml", "events.jsonl", "tasks", "gates"}


def cli(ws, *args):
    return subprocess.run([sys.executable, WF, *args, "--workspace", ws], capture_output=True, text=True, encoding="utf-8", timeout=60)


class HomologacionTests(unittest.TestCase):
    def test_every_scenario_writes_common_run_files(self):
        with tempfile.TemporaryDirectory() as ws:
            for sc in ("greenfield", "Brownfield", "EVOLUTION"):
                p = cli(ws, "init", "--run-id", sc.lower(), "--scenario", sc)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertTrue(COMMON <= set(os.listdir(Path(ws) / ".iap_kbm/web-platform-design/runs" / sc.lower())))

    def test_g0_refuses_empty_sources_and_accepts_filled_scope(self):
        with tempfile.TemporaryDirectory() as ws:
            cli(ws, "init", "--run-id", "r", "--scenario", "greenfield")
            run = Path(ws) / ".iap_kbm/web-platform-design/runs/r"
            p = cli(ws, "approve-gate", "--run-id", "r", "--gate", "G0", "--actor", "human:x", "--evidence", "e")
            self.assertNotEqual(p.returncode, 0)
            scope = yaml.safe_load((run / "scope.yaml").read_text(encoding="utf-8"))
            scope.update(sources=["DSP-001"], missing_sources=[])
            (run / "scope.yaml").write_text(yaml.safe_dump(scope), encoding="utf-8")
            (Path(ws) / "decision.md").write_text("G0 revisado", encoding="utf-8")
            self.assertEqual(cli(ws, "approve-gate", "--run-id", "r", "--gate", "G0", "--actor", "human:x", "--evidence", "decision.md").returncode, 0)

    def test_greenfield_omits_reconstruction_gate(self):
        with tempfile.TemporaryDirectory() as ws:
            cli(ws, "init", "--run-id", "g", "--scenario", "greenfield")
            plan = yaml.safe_load((Path(ws) / ".iap_kbm/web-platform-design/runs/g/plan.yaml").read_text(encoding="utf-8"))
            self.assertIn("omitted", next(g for g in plan["gates"] if g["id"] == "G1"))


if __name__ == "__main__":
    unittest.main()
