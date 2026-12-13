import tempfile
import unittest
from pathlib import Path

from iap_kbm_core.locking import workspace_lock


class WorkspaceGuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def rejected(self, workspace):
        with self.assertRaisesRegex(ValueError, "project root"):
            with workspace_lock(workspace):
                pass
        self.assertEqual(list(self.root.rglob(".iap-kbm-workflow.lock")), [])

    def test_rejects_folder_inside_operational_dir(self):
        nested = self.root / ".iap_kbm" / "webdav-service"
        nested.mkdir(parents=True)
        self.rejected(nested)

    def test_rejects_operational_dir_itself(self):
        (self.root / ".iap_kbm").mkdir()
        self.rejected(self.root / ".iap_kbm")

    def test_missing_workspace_says_not_to_create_it(self):
        self.rejected(self.root / "webdav-service")

    def test_accepts_project_root(self):
        with workspace_lock(self.root):
            self.assertTrue((self.root / ".iap-kbm-workflow.lock").is_file())


if __name__ == "__main__":
    unittest.main()
