import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from iap_kbm_core import run_core


def git(ws, *args):
    subprocess.run(["git", "-C", str(ws), *args], check=True, capture_output=True)


class GitProvenance(unittest.TestCase):
    def test_outside_a_repository_is_reported_not_raised(self):
        with TemporaryDirectory() as d:
            res = run_core.git_provenance(Path(d))
            self.assertFalse(res["available"])
            self.assertTrue(res["reason"])

    def test_records_repo_branch_commit_and_dirty_ignoring_run_folder(self):
        with TemporaryDirectory() as d:
            ws = Path(d)
            git(ws, "init", "-q", "-b", "knowledge/kq-1-roles")
            git(ws, "config", "user.email", "t@example.com")
            git(ws, "config", "user.name", "t")
            git(ws, "remote", "add", "origin", "https://user:secret-token@example.com/org/kb.git")
            (ws / "US-001.md").write_text("x\n")
            git(ws, "add", ".")
            git(ws, "commit", "-q", "-m", "init")
            sha = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            (ws / ".iap_kbm" / "p" / "runs" / "R1").mkdir(parents=True)
            (ws / ".iap_kbm" / "p" / "runs" / "R1" / "run.yaml").write_text("a: 1\n")
            res = run_core.git_provenance(ws)
            self.assertEqual(res, {"available": True, "repository": "https://example.com/org/kb.git",
                                   "branch": "knowledge/kq-1-roles", "commit_sha": sha, "dirty": False,
                                   "path_in_repo": "."})
            (ws / "US-001.md").write_text("cambio\n")
            self.assertTrue(run_core.git_provenance(ws)["dirty"])

    def test_safe_remote_strips_credentials(self):
        self.assertEqual(run_core._safe_remote("https://oauth2:abc@gitlab.example/x.git"), "https://gitlab.example/x.git")
        self.assertEqual(run_core._safe_remote("git@github.com:o/r.git"), "git@github.com:o/r.git")
        self.assertIsNone(run_core._safe_remote(None))


if __name__ == "__main__":
    unittest.main()


class RunRecordsProvenance(unittest.TestCase):
    """init guarda meta.git en run.yaml y approve-gate guarda git en la decisión del gate."""
    CLI = Path(__file__).resolve().parents[3] / "architecture-design/scripts/workflow.py"

    def call(self, root, command, *args):
        import sys
        p = subprocess.run([sys.executable, str(self.CLI), command, "--workspace", str(root), "--run-id", "demo", *args],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_init_and_approve_record_commit(self):
        import yaml
        with TemporaryDirectory() as d:
            root = Path(d)
            git(root, "init", "-q", "-b", "main")
            git(root, "config", "user.email", "t@example.com")
            git(root, "config", "user.name", "t")
            (root / "source.md").write_text("Raw requirement.\n")
            git(root, "add", ".")
            git(root, "commit", "-q", "-m", "init")
            sha = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            run_dir = root / ".iap_kbm/architecture-design/runs/demo"
            self.call(root, "init", "--scenario", "greenfield")
            meta = yaml.safe_load((run_dir / "run.yaml").read_text())["meta"]
            self.assertEqual((meta["git"]["commit_sha"], meta["git"]["branch"]), (sha, "main"))
            scope = yaml.safe_load((run_dir / "scope.yaml").read_text())
            scope.update(sources=["source.md"], missing_sources=[])
            (run_dir / "scope.yaml").write_text(yaml.safe_dump(scope))
            for omission in meta["omissions"]:
                self.call(root, "justify-omission", "--gate", omission["gate"], "--text", "demo")
            ev = run_dir / "gates" / "G0" / "evidence" / "proposal.md"
            ev.write_text("Review evidence")
            self.call(root, "propose-gate", "--gate", "G0", "--result", "READY", "--check", "demo", "--evidence", str(ev))
            self.call(root, "approve-gate", "--gate", "G0", "--actor", "human:demo", "--evidence", "DEMO-1")
            run = yaml.safe_load((run_dir / "run.yaml").read_text())
            self.assertEqual(run["workspace_root"], ".")
            proposal = yaml.safe_load((run_dir / "gates" / "G0" / "proposal.yaml").read_text())
            self.assertEqual(proposal["evidence_refs"],
                             [".iap_kbm/architecture-design/runs/demo/gates/G0/evidence/proposal.md"])
            decision = yaml.safe_load((run_dir / "gates.yaml").read_text())["G0"]["decision"]
            self.assertEqual(decision["git"]["commit_sha"], sha)
            self.assertIs(decision["git"]["dirty"], False)
