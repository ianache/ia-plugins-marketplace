import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from iap_kbm_core import recovery


class RecoveryTests(unittest.TestCase):
    def test_interrupted_commit_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = recovery.atomic_bytes
            def interrupted(path, data):
                if Path(path).name == "gates.yaml":
                    raise OSError("simulated interruption")
                original(path, data)
            with patch.object(recovery, "atomic_bytes", side_effect=interrupted):
                with self.assertRaises(OSError):
                    recovery.commit(root, {"ledger.yaml": "tasks: {}\n",
                                           "gates.yaml": "G0: APPROVED\n"})
            self.assertTrue((root / ".state-journal.json").exists())
            recovery.recover(root)
            self.assertEqual((root / "gates.yaml").read_text(), "G0: APPROVED\n")
            self.assertEqual((root / "ledger.yaml").read_text(), "tasks: {}\n")
            self.assertFalse((root / ".state-journal.json").exists())
            recovery.recover(root)

    def test_invalid_journal_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".state-journal.json").write_text(json.dumps({"../escape": "bad"}))
            with self.assertRaises(ValueError):
                recovery.recover(root)
