import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from iap_kbm_core import approval_recovery, run_core


class ApprovalRecoveryTests(unittest.TestCase):
    def test_interrupted_promotion_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = Mock()
            run.ws = root
            run.dir = root / "run"
            run.dir.mkdir()
            run.gates = {"G1": {"status": "PENDING"}}
            artifact = root / "artifact.md"
            artifact.write_text("---\ntype: ADR\nstatus: draft\n---\nBody\n")
            approval_recovery.prepare(run, "G1", "human:reviewer", "MR-1", [artifact])
            with patch.object(run_core, "okf_promote", side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    approval_recovery.finish(run)
            self.assertTrue((run.dir / ".approval-intent.json").exists())
            self.assertTrue((run.dir / "gates/G1/decision.yaml").exists())
            records = [{"path": "artifact.md", "sha256": run_core.okf_digest(artifact)}]
            with patch.object(run_core, "okf_promote", return_value=records):
                approval_recovery.finish(run)
            self.assertEqual(run.gates["G1"]["status"], "APPROVED")
            self.assertFalse((run.dir / ".approval-intent.json").exists())
            approval_recovery.finish(run)
            run.event.assert_called_once()

    def test_changed_artifact_blocks_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = Mock()
            run.ws = run.dir = root
            artifact = root / "artifact.md"
            artifact.write_text("original")
            approval_recovery.prepare(run, "G1", "human:reviewer", "MR-1", [artifact])
            artifact.write_text("changed")
            with self.assertRaises(ValueError):
                approval_recovery.finish(run)
            self.assertTrue((root / ".approval-intent.json").exists())
