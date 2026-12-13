import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from iap_kbm_core.approval_auth import authenticate_approval
from iap_kbm_core import approval_recovery, run_core


class ApprovalAuthTests(unittest.TestCase):
    def test_fail_closed_and_identity_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = SimpleNamespace(ws=Path(tmp), id="r1", plan={"revision": 2}, spec={})
            def approve():
                return authenticate_approval(run, "human:alice", "G1", "MR-1")
            with self.assertRaises(ValueError):
                approve()
            for identity in (None, {"actor": "human:bob", "authorized": True},
                             {"actor": "human:alice", "authorized": False},
                             {"actor": "human:alice", "authorized": True, "issuer": "mock"}):
                run.spec["approval_verifier"] = lambda request: identity
                with self.assertRaises(ValueError):
                    approve()
            def verifier(request):
                self.assertEqual(request, {"actor": "human:alice", "gate": "G1",
                    "run_id": "r1", "workspace": tmp, "evidence": "MR-1", "plan_revision": 2})
                return {"actor": "human:alice", "authorized": True,
                        "issuer": "mock", "subject": "alice-123"}
            run.spec["approval_verifier"] = verifier
            self.assertEqual(approve(), {"issuer": "mock", "subject": "alice-123"})

    def test_verified_identity_survives_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = run_core.Run(tmp, "r1", {"orchestrator_root": "runs"})
            run.dir.mkdir(parents=True)
            run.run = {"status": "IN_PROGRESS"}
            run.plan = {"tasks": [], "gates": [{"id": "G1"}]}
            run.ledger = {"tasks": {"T01": {"status": "DONE"}}}
            run.gates = {"G1": {"status": "PENDING"}}
            identity = {"issuer": "mock", "subject": "alice-123"}
            approval_recovery.prepare(run, "G1", "human:alice", "MR-1", [], identity=identity)
            approval_recovery.finish(run)
            decision = run_core._load(run.dir / "gates/G1/decision.yaml")
            self.assertTrue(decision["actor_authenticated_by_script"])
            self.assertEqual(decision["identity"], identity)
            self.assertEqual(run.gates["G1"]["status"], "APPROVED")
