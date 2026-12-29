"""Contrato común de run (iap_kbm_core) para mobile-application-design."""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

import yaml

WF = str(Path(__file__).resolve().parents[1] / "scripts" / "workflow.py")
COMMON = {"run.yaml", "plan.yaml", "ledger.yaml", "gates.yaml", "events.jsonl", "tasks", "gates"}


def cli(ws, *args):
    return subprocess.run([sys.executable, WF, *args, "--workspace", ws], capture_output=True, text=True, encoding="utf-8", timeout=60)


class HomologacionTests(unittest.TestCase):
    def test_every_scenario_writes_common_run_files_and_case_insensitive(self):
        with tempfile.TemporaryDirectory() as ws:
            for sc in ("greenfield", "Brownfield", "EVOLUTION"):
                p = cli(ws, "init", "--run-id", sc.lower(), "--scenario", sc)
                self.assertEqual(p.returncode, 0, p.stderr)
                run = Path(ws) / ".iap_kbm/mobile-application-design/runs" / sc.lower()
                self.assertTrue(COMMON <= set(os.listdir(run)))
                self.assertEqual(yaml.safe_load((run / "run.yaml").read_text(encoding="utf-8"))["meta"]["scenario"], sc.lower())

    def test_greenfield_plan_has_four_tasks_and_omits_g1_and_g5(self):
        with tempfile.TemporaryDirectory() as ws:
            cli(ws, "init", "--run-id", "g", "--scenario", "greenfield")
            plan = yaml.safe_load((Path(ws) / ".iap_kbm/mobile-application-design/runs/g/plan.yaml").read_text(encoding="utf-8"))
            self.assertEqual([t["gate"] for t in plan["tasks"]], ["G2", "G3", "G4", "G6"])
            omitted = [g["id"] for g in plan["gates"] if "omitted" in g]
            self.assertEqual(omitted, ["G1", "G5"])

    def test_first_task_cannot_start_before_its_gate_chain_allows(self):
        with tempfile.TemporaryDirectory() as ws:
            cli(ws, "init", "--run-id", "b", "--scenario", "brownfield")
            p = subprocess.run([sys.executable, WF, "start", "--workspace", ws, "--run-id", "b", "--task", "T02", "--actor", "agent"],
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertNotEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
