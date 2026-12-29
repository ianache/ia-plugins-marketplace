"""CA-04.3: approve a gate under an explicit upstream waiver without promoting its documents."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

CLI = Path(__file__).resolve().parents[3] / "architecture-design/scripts/workflow.py"


class UpstreamWaiverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run_dir = self.root / ".iap_kbm/architecture-design/runs/demo"
        self.call("init", "--scenario", "greenfield")
        (self.root / "source.md").write_text("Raw requirement, not an OKF document.\n")
        scope = self.load("scope.yaml")
        scope.update(sources=["source.md"], missing_sources=[])
        (self.run_dir / "scope.yaml").write_text(yaml.safe_dump(scope))
        for omission in self.load("run.yaml")["meta"]["omissions"]:
            self.call("justify-omission", "--gate", omission["gate"], "--text", "Greenfield demo")
        self.tasks = {t["gate"]: t for t in self.load("plan.yaml")["tasks"]}
        self.propose("G0")
        self.approve("G0")

    def call(self, command, *args, ok=True):
        p = subprocess.run([sys.executable, str(CLI), command, "--workspace", str(self.root),
                            "--run-id", "demo", *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(p.returncode == 0, ok, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def load(self, name):
        return yaml.safe_load((self.run_dir / name).read_text(encoding="utf-8"))

    def propose(self, gate):
        evidence = self.run_dir / "gates" / gate / "evidence" / "proposal.md"
        evidence.write_text("Review evidence")
        self.call("propose-gate", "--gate", gate, "--result", "READY", "--check", "demo",
                  "--evidence", str(evidence))

    def approve(self, gate, *extra, actor="human:demo", ok=True):
        return self.call("approve-gate", "--gate", gate, "--actor", actor,
                         "--evidence", "DEMO-1", *extra, ok=ok)

    def produce(self, gate, condition):
        task = self.tasks[gate]
        tid, out = task["id"], task["outputs"][0]
        path = self.root / out["path"] / (tid + ".md")
        path.parent.mkdir(parents=True, exist_ok=True)
        meta = {"type": out["type"], "id": "DEMO-" + tid, "title": "Demo", "description": "Demo output",
                "version": "0.1.0", "status": "draft", "x-condition": condition, "owner": "demo",
                "classification": "internal", "tags": ["demo"],
                "generated": {"by": task["skill"], "at": "2026-01-01T00:00:00Z"},
                "sources": [{"resource": "source.md"}]}
        path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n# Demo\nText.\n")
        manifest = self.root / (tid + ".json")
        manifest.write_text(json.dumps({"producer": task["skill"], "inputs": [],
            "outputs": [path.relative_to(self.root).as_posix()], "sources": ["source.md"],
            "open_questions": [], "gate": gate, "status": "READY"}))
        self.call("start", "--task", tid)
        self.call("review", "--task", tid, "--evidence", str(manifest))
        self.call("complete", "--task", tid, "--evidence", str(manifest))
        self.propose(gate)
        return path

    def status(self, gate):
        return self.load("gates.yaml")[gate]["status"]

    def test_marked_document_blocks_plain_approval_and_names_the_flag(self):
        self.produce("G1", "waived-upstream")
        output = self.approve("G1", ok=False)
        self.assertIn("--waive-upstream", output)
        self.assertNotIn("Traceback", output)
        self.assertEqual(self.status("G1"), "PROPOSED")

    def test_waiver_approves_gate_and_keeps_document_draft(self):
        doc = self.produce("G1", "waived-upstream")
        before = doc.read_bytes()
        self.approve("G1", "--waive-upstream", "No stable requirements yet")
        self.assertEqual(self.status("G1"), "APPROVED")
        self.assertEqual(doc.read_bytes(), before)
        gate = self.load("gates.yaml")["G1"]
        self.assertEqual(gate["artifacts"], [])
        self.assertEqual(gate["waiver"]["by"], "human:demo")
        self.assertEqual(len(gate["waiver"]["artifacts"]), 1)
        entry = self.load("ledger.yaml")["waivers"][0]
        self.assertEqual((entry["gate"], entry["justification"]), ("G1", "No stable requirements yet"))
        self.call("check", "--ci")
        self.call("start", "--task", self.tasks["G2"]["id"])

    def test_waiver_requires_human_and_justification(self):
        self.produce("G1", "waived-upstream")
        self.approve("G1", "--waive-upstream", "reason", actor="process:bot", ok=False)
        self.approve("G1", "--waive-upstream", "  ", ok=False)
        self.assertEqual(self.status("G1"), "PROPOSED")

    def test_waiver_does_not_cover_other_conditions(self):
        self.produce("G1", "has-assumptions")
        self.approve("G1", "--waive-upstream", "reason", ok=False)
        self.assertEqual(self.status("G1"), "PROPOSED")

    def test_waiver_needs_a_marked_document(self):
        self.produce("G1", "clean")
        self.approve("G1", "--waive-upstream", "reason", ok=False)
        self.assertEqual(self.status("G1"), "PROPOSED")

    def test_later_gates_inherit_the_waiver_and_handoff_rejects_it(self):
        self.produce("G1", "waived-upstream")
        self.approve("G1", "--waive-upstream", "reason")
        doc = self.produce("G2", "clean")
        self.assertIn("waived-upstream", self.approve("G2", ok=False))
        doc.write_text(doc.read_text().replace("x-condition: clean", "x-condition: waived-upstream"))
        self.approve("G2", "--waive-upstream", "reason")
        self.produce("G3", "waived-upstream")
        self.approve("G3", "--waive-upstream", "reason")
        self.produce("G6", "waived-upstream")
        self.approve("G6", "--waive-upstream", "reason", ok=False)
        self.assertEqual(self.status("G6"), "PROPOSED")

    def test_closing_the_gap_reopens_and_allows_promotion(self):
        doc = self.produce("G1", "waived-upstream")
        self.approve("G1", "--waive-upstream", "reason")
        doc.write_text(doc.read_text().replace("x-condition: waived-upstream", "x-condition: clean"))
        self.call("status")
        self.assertEqual(self.status("G1"), "REOPENED")
        self.propose("G1")
        self.approve("G1")
        self.assertIn("status: stable", doc.read_text())
        self.assertNotIn("waiver", self.load("gates.yaml")["G1"])
        self.assertEqual(len(self.load("ledger.yaml")["waivers"]), 1)


if __name__ == "__main__":
    unittest.main()
