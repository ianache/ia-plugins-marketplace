"""Exercise independent worker processes against the same real run ledger."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

CLI = """
from iap_kbm_core.run_core import main
def plan(a):
    return {"tasks": [
        {"id": "T01", "skill": "a", "gate": "G1", "depends_on": [], "outputs": []},
        {"id": "T02", "skill": "b", "gate": "G1", "depends_on": [], "outputs": []},
        {"id": "T03", "skill": "c", "gate": "G2", "depends_on": ["T01", "T02"], "outputs": []}],
        "gates": [{"id": "G1", "after": ["T01", "T02"]},
                  {"id": "G2", "after": ["T03"], "requires": ["G1"]}]}
main({"plugin": "test", "orchestrator_root": "runs", "build_plan": plan})
"""


class ConcurrentWorkersTests(unittest.TestCase):
    def test_parallel_workers_and_duplicate_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def launch(command, *args):
                return subprocess.Popen(
                    [sys.executable, "-c", CLI, command, "--workspace", tmp,
                     "--run-id", "parallel", *args],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            def wait(p):
                out, err = p.communicate(timeout=30)
                return p.returncode, out + err
            def success(p):
                code, output = wait(p)
                self.assertEqual(code, 0, output)
            success(launch("init"))
            workers = [launch("start", "--task", tid)
                       for tid in ("T01", "T02", "T01")]
            results = [wait(p) for p in workers]
            self.assertEqual(sum(code == 0 for code, _ in results), 2, results)
            ledger_path = root / "runs/parallel/ledger.yaml"
            ledger = yaml.safe_load(ledger_path.read_text())
            for tid in ("T01", "T02"):
                self.assertEqual(ledger["tasks"][tid]["status"], "IN_PROGRESS")
                self.assertEqual(ledger["tasks"][tid]["execution_count"], 1)
            self.assertNotEqual(ledger["tasks"]["T01"]["execution_id"],
                                ledger["tasks"]["T02"]["execution_id"])
            self.assertNotEqual(wait(launch("start", "--task", "T03"))[0], 0)
            for tid in ("T01", "T02"):
                (root / (tid + ".txt")).write_text(tid)
            workers = [launch("complete", "--task", tid, "--evidence", tid + ".txt")
                       for tid in ("T01", "T02")]
            for p in workers:
                success(p)
            ledger = yaml.safe_load(ledger_path.read_text())
            for tid in ("T01", "T02"):
                self.assertEqual(ledger["tasks"][tid]["status"], "DONE")
                evidence = ledger["tasks"][tid]["evidence"]
                self.assertEqual(len(evidence), 1)
                self.assertEqual((root / "runs/parallel" / evidence[0]["path"]).read_text(), tid)
            success(launch("start", "--task", "T03"))
