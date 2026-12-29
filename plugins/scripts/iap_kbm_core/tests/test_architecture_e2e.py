"""End-to-end smoke test of the actual Architecture Design CLI."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

CLI = Path(__file__).resolve().parents[3] / "architecture-design/scripts/workflow.py"


class ArchitectureE2ETests(unittest.TestCase):
    def test_greenfield(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / ".iap_kbm/architecture-design/runs/demo"
            def call(command, *args, ok=True):
                p = subprocess.run([sys.executable, str(CLI), command,
                    "--workspace", tmp, "--run-id", "demo", *args],
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(p.returncode == 0, ok, p.stdout + p.stderr)
            def load(name):
                return yaml.safe_load((run / name).read_text())
            def approve(gate, ok=True):
                call("approve-gate", "--gate", gate, "--actor", "human:demo",
                     "--evidence", "DEMO-1", ok=ok)
            call("init", "--scenario", "greenfield")
            plan = load("plan.yaml")
            approve("G0", ok=False)
            source = root / "source.md"
            source.write_text("---\ntype: BR\nstatus: stable\n---\nAccess requires authentication.\n")
            scope = load("scope.yaml")
            scope.update(sources=["source.md"], missing_sources=[])
            (run / "scope.yaml").write_text(yaml.safe_dump(scope))
            evidence = run / "gates/G0/evidence/scope.md"
            evidence.write_text("Scope review")
            call("propose-gate", "--gate", "G0", "--result", "READY", "--check", "scope", "--evidence", str(source), ok=False)
            call("propose-gate", "--gate", "G0", "--result", "READY", "--check", "scope", "--evidence", str(evidence))
            approve("G0")
            for omission in load("run.yaml")["meta"]["omissions"]:
                call("justify-omission", "--gate", omission["gate"], "--text", "Greenfield demo")
            for task in plan["tasks"]:
                tid, gate = task["id"], task["gate"]
                call("start", "--task", tid)
                out = task["outputs"][0]
                path = root / out["path"] / (tid + ".md")
                path.parent.mkdir(parents=True, exist_ok=True)
                meta = {"type": out["type"], "id": "DEMO-" + tid, "title": "Demo architecture",
                        "description": "Demo output", "version": "0.1.0", "status": "draft",
                        "owner": "demo", "classification": "internal", "tags": ["demo"],
                        "generated": {"by": task["skill"], "at": "2026-01-01T00:00:00Z"},
                        "sources": [{"resource": "source.md"}], "x-condition": "clean"}
                path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False)
                                + "---\n# Demo architecture\nAccess requires authentication.\n")
                manifest = root / (tid + ".json")
                manifest.write_text(json.dumps({"producer": task["skill"], "inputs": [],
                    "outputs": [str(path.relative_to(root))], "sources": ["source.md"],
                    "open_questions": [], "gate": gate, "status": "READY"}))
                call("review", "--task", tid, "--evidence", str(manifest))
                call("complete", "--task", tid, "--evidence", str(manifest))
                evidence = run / "gates" / gate / "evidence" / "proposal.md"
                evidence.write_text("Review evidence")
                call("propose-gate", "--gate", gate, "--result", "READY",
                     "--check", "demo", "--evidence", str(evidence))
                approve(gate)
            self.assertEqual(load("run.yaml")["status"], "DONE")
            self.assertTrue(all(g["status"] in ("APPROVED", "OMITTED")
                                for g in load("gates.yaml").values()))
            call("check", "--ci")
