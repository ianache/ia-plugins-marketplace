#!/usr/bin/env python3
"""Behavioral tests for KB CI/CD Initializer"""

import unittest
import json
import tempfile
import subprocess
from pathlib import Path
from init_ci_cd import detect_platform, init_github, init_gitlab, ensure_dirs


class TestPlatformDetection(unittest.TestCase):
    """Test platform detection from git remotes"""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        subprocess.run("git init", shell=True, cwd=self.temp_dir, capture_output=True)

    def test_detect_github(self):
        """Detect GitHub from remote URL"""
        subprocess.run(
            "git remote add origin https://github.com/user/repo.git",
            shell=True, cwd=self.temp_dir, capture_output=True
        )
        platform, error = detect_platform(self.temp_dir)
        self.assertEqual(platform, "github")
        self.assertIsNone(error)

    def test_detect_gitlab(self):
        """Detect GitLab from remote URL"""
        subprocess.run(
            "git remote add origin https://gitlab.com/user/repo.git",
            shell=True, cwd=self.temp_dir, capture_output=True
        )
        platform, error = detect_platform(self.temp_dir)
        self.assertEqual(platform, "gitlab")
        self.assertIsNone(error)

    def test_detect_unknown_no_remote(self):
        """Return unknown when no remote configured"""
        platform, error = detect_platform(self.temp_dir)
        self.assertEqual(platform, "unknown")
        self.assertIsNotNone(error)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)


class TestGitHubInitialization(unittest.TestCase):
    """Test GitHub Actions workflow initialization"""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        subprocess.run("git init", shell=True, cwd=self.temp_dir, capture_output=True)
        subprocess.run(
            "git remote add origin https://github.com/user/repo.git",
            shell=True, cwd=self.temp_dir, capture_output=True
        )

    def test_init_github_creates_workflow(self):
        """GitHub init creates workflow file"""
        ensure_dirs(self.temp_dir, "github")
        result = init_github(self.temp_dir)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["platform"], "github")
        self.assertGreater(len(result["files_created"]), 0)

        # Verify files exist
        workflow_path = Path(self.temp_dir) / ".github" / "workflows" / "kb-quality-gate.yml"
        self.assertTrue(workflow_path.exists())

    def test_init_github_workflow_content(self):
        """GitHub workflow contains expected jobs"""
        ensure_dirs(self.temp_dir, "github")
        init_github(self.temp_dir)

        workflow_path = Path(self.temp_dir) / ".github" / "workflows" / "kb-quality-gate.yml"
        content = workflow_path.read_text()

        # Verify expected jobs
        self.assertIn("validate-okf", content)
        self.assertIn("check-drift", content)
        self.assertIn("quality-report", content)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)


class TestGitLabInitialization(unittest.TestCase):
    """Test GitLab CI pipeline initialization"""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        subprocess.run("git init", shell=True, cwd=self.temp_dir, capture_output=True)
        subprocess.run(
            "git remote add origin https://gitlab.com/user/repo.git",
            shell=True, cwd=self.temp_dir, capture_output=True
        )

    def test_init_gitlab_creates_config(self):
        """GitLab init creates .gitlab-ci.yml"""
        ensure_dirs(self.temp_dir, "gitlab")
        result = init_gitlab(self.temp_dir)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["platform"], "gitlab")
        self.assertGreater(len(result["files_created"]), 0)

        # Verify files exist
        gitlab_ci_path = Path(self.temp_dir) / ".gitlab-ci.yml"
        self.assertTrue(gitlab_ci_path.exists())

    def test_init_gitlab_pipeline_content(self):
        """GitLab pipeline contains expected stages"""
        ensure_dirs(self.temp_dir, "gitlab")
        init_gitlab(self.temp_dir)

        gitlab_ci_path = Path(self.temp_dir) / ".gitlab-ci.yml"
        content = gitlab_ci_path.read_text()

        # Verify expected jobs
        self.assertIn("validate-okf:", content)
        self.assertIn("check-drift:", content)
        self.assertIn("quality-report:", content)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)


class TestInitializerIntegration(unittest.TestCase):
    """Integration tests for full initialization flow"""

    def test_github_init_next_steps(self):
        """GitHub init returns appropriate next steps"""
        temp_dir = tempfile.mkdtemp()
        try:
            subprocess.run("git init", shell=True, cwd=temp_dir, capture_output=True)
            subprocess.run(
                "git remote add origin https://github.com/user/repo.git",
                shell=True, cwd=temp_dir, capture_output=True
            )

            ensure_dirs(temp_dir, "github")
            result = init_github(temp_dir)

            self.assertIn("next_steps", result)
            self.assertIsInstance(result["next_steps"], list)
            self.assertGreater(len(result["next_steps"]), 0)
        finally:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

    def test_gitlab_init_next_steps(self):
        """GitLab init returns appropriate next steps"""
        temp_dir = tempfile.mkdtemp()
        try:
            subprocess.run("git init", shell=True, cwd=temp_dir, capture_output=True)
            subprocess.run(
                "git remote add origin https://gitlab.com/user/repo.git",
                shell=True, cwd=temp_dir, capture_output=True
            )

            ensure_dirs(temp_dir, "gitlab")
            result = init_gitlab(temp_dir)

            self.assertIn("next_steps", result)
            self.assertIsInstance(result["next_steps"], list)
            self.assertGreater(len(result["next_steps"]), 0)
        finally:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
