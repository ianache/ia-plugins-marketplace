"""Contrato común de run (iap_kbm_core) para ux-ui-design."""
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
                run = Path(ws) / ".iap_kbm/ux-ui-design/runs" / sc.lower()
                self.assertTrue(COMMON <= set(os.listdir(run)))

    def test_plan_has_g0_then_six_tasks_and_six_gates(self):
        with tempfile.TemporaryDirectory() as ws:
            cli(ws, "init", "--run-id", "g", "--scenario", "greenfield")
            plan = yaml.safe_load((Path(ws) / ".iap_kbm/ux-ui-design/runs/g/plan.yaml").read_text(encoding="utf-8"))
            self.assertEqual([g["id"] for g in plan["gates"]], ["G0", "G1", "G2", "G3", "G4", "G5", "G6"])
            self.assertEqual(len(plan["tasks"]), 6)

    def test_first_task_waits_for_g0(self):
        with tempfile.TemporaryDirectory() as ws:
            cli(ws, "init", "--run-id", "g", "--scenario", "greenfield")
            p = subprocess.run([sys.executable, WF, "start", "--workspace", ws, "--run-id", "g", "--task", "T01", "--actor", "agent"],
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("G0", p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
