"""Contrato común de run (iap_kbm_core) para infra-architecture-design."""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

import yaml

CLI = Path(__file__).resolve().parents[1] / "skills/infrastructure-orchestrator/scripts/workflow.py"
MAP = yaml.safe_load((Path(__file__).resolve().parents[1] / "skills/infrastructure-orchestrator/assets/dependency-map.yaml").read_text(encoding="utf-8"))
COMMON = {"run.yaml", "plan.yaml", "ledger.yaml", "gates.yaml", "events.jsonl", "tasks", "gates"}


class HomologacionTests(unittest.TestCase):
    def run_cli(self, ws, *args):
        return subprocess.run([sys.executable, str(CLI), *args, "--workspace", ws],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def test_every_mode_writes_the_common_run_files(self):
        with tempfile.TemporaryDirectory() as ws:
            for mode in MAP["modes"]:
                p = self.run_cli(ws, "init", "--run-id", mode, "--mode", mode)
                self.assertEqual(p.returncode, 0, p.stderr)
                run = Path(ws) / ".iap_kbm/infra-architecture-design/runs" / mode
                self.assertTrue(COMMON <= set(os.listdir(run)), sorted(os.listdir(run)))

    def test_plan_tasks_and_gates_come_from_dependency_map(self):
        with tempfile.TemporaryDirectory() as ws:
            self.assertEqual(self.run_cli(ws, "init", "--run-id", "g", "--mode", "greenfield").returncode, 0)
            plan = yaml.safe_load((Path(ws) / ".iap_kbm/infra-architecture-design/runs/g/plan.yaml").read_text(encoding="utf-8"))
            self.assertEqual([t["id"] for t in plan["tasks"]], [t["id"] for t in MAP["modes"]["greenfield"]["tasks"]])
            self.assertEqual([g["id"] for g in plan["gates"]], [g["id"] for g in MAP["gates"]])

    def test_task_cannot_start_before_its_gate_is_approved(self):
        with tempfile.TemporaryDirectory() as ws:
            self.run_cli(ws, "init", "--run-id", "g", "--mode", "greenfield")
            p = self.run_cli(ws, "start", "--run-id", "g", "--task", "T2_architecture", "--actor", "agent")
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("G1_BASELINE_APPROVED", p.stderr + p.stdout)


if __name__ == "__main__":
    unittest.main()
