import json
from types import SimpleNamespace
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from iap_kbm_core import approval_recovery, run_core


class OKFIntegrationTests(unittest.TestCase):
    def test_real_promotion_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            spec = {"orchestrator_root": "runs", "plugin": "integration-test",
                    "plugin_version": "1.0.0", "pathmap_version": "1.0.0",
                    "build_plan": lambda _: {
                        "tasks": [{"id": "T01", "gate": "G1", "outputs": []}],
                        "gates": [{"id": "G1", "after": ["T01"]}]}}
            run_core.cmd_init(spec, SimpleNamespace(workspace=ws, run_id="integration"))
            run = run_core.Run(ws, "integration", spec).open()
            run.ledger["tasks"]["T01"]["status"] = "DONE"
            run.save()
            source = ws / "source.md"
            source.write_text("---\ntype: BR\nstatus: stable\n---\nAccess requires authentication.\n")
            artifact = ws / "decision.md"
            artifact.write_text("---\ntype: ADR\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# Decision\nRequire authenticated access.\n")
            approval_recovery.prepare(run, "G1", "human:reviewer", "MR-1", [artifact])
            unlink = Path.unlink
            def interrupt(path, *args, **kwargs):
                if path.name == ".approval-intent.json":
                    raise OSError("interrupted before journal removal")
                return unlink(path, *args, **kwargs)
            with patch.object(Path, "unlink", interrupt):
                with self.assertRaises(OSError):
                    approval_recovery.finish(run)
            self.assertEqual(run_core.okf_meta(artifact)[1], "stable")
            approval_recovery.finish(run)
            self.assertEqual(run_core._load(run.dir / "gates.yaml")["G1"]["status"], "APPROVED")
            events = [json.loads(line) for line in (run.dir / "events.jsonl").read_text().splitlines()]
            self.assertEqual(sum(e.get("approved_by") == "human:reviewer" for e in events), 1)
            self.assertFalse((run.dir / ".approval-intent.json").exists())
