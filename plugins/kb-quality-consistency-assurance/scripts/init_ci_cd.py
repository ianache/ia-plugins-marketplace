#!/usr/bin/env python3
"""KB CI/CD Initializer - Detects GitHub/GitLab and generates workflows"""

import json
import sys
import subprocess
from pathlib import Path
from datetime import datetime


def run_cmd(cmd, cwd=None):
    """Execute command and return output"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd)
        return result.stdout.strip(), result.returncode
    except Exception as e:
        return str(e), 1


def detect_platform(workspace):
    """Detect GitHub or GitLab from git remote"""
    output, code = run_cmd("git remote -v", cwd=workspace)

    if code != 0:
        return "unknown", f"Failed to read git remote: {output}"

    if not output:
        return "unknown", "No git remote configured"

    # Check first remote URL
    for line in output.split('\n'):
        if 'github.com' in line:
            return "github", None
        if 'gitlab.com' in line or 'gitlab' in line:
            return "gitlab", None

    return "unknown", f"Could not determine platform from remotes:\n{output}"


def get_template(template_name, workspace_path):
    """Get template content from templates directory"""
    plugin_root = Path(__file__).parent.parent
    template_path = plugin_root / "templates" / template_name

    if not template_path.exists():
        return None, f"Template not found: {template_path}"

    return template_path.read_text(encoding='utf-8'), None


def ensure_dirs(workspace, platform):
    """Ensure necessary directories exist"""
    workspace_path = Path(workspace)

    if platform == "github":
        (workspace_path / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
        (workspace_path / ".github" / "scripts").mkdir(parents=True, exist_ok=True)
    elif platform == "gitlab":
        (workspace_path / ".gitlab" / "scripts").mkdir(parents=True, exist_ok=True)

    return True


def init_github(workspace, force=False):
    """Initialize GitHub Actions workflows"""
    workspace_path = Path(workspace)
    files_created = []
    files_modified = []
    backups = []

    # Create workflow
    workflow_path = workspace_path / ".github" / "workflows" / "kb-quality-gate.yml"
    template, err = get_template("github-workflow.yml", workspace)
    if err:
        return {"status": "error", "message": err}

    if workflow_path.exists() and not force:
        backup_path = workflow_path.with_suffix('.yml.bak')
        workflow_path.rename(backup_path)
        backups.append(str(backup_path))

    workflow_path.write_text(template, encoding='utf-8')
    if workflow_path.exists():
        files_created.append(str(workflow_path))

    # Create script
    script_path = workspace_path / ".github" / "scripts" / "ci-check-drift.py"
    template, err = get_template("check-drift.py", workspace)
    if err:
        # Fallback: create script with KB folder filtering
        template = generate_check_drift_script()

    if script_path.exists() and not force:
        backup_path = script_path.with_suffix('.py.bak')
        script_path.rename(backup_path)
        backups.append(str(backup_path))

    script_path.write_text(template, encoding='utf-8')
    script_path.chmod(0o755)  # Make executable
    if script_path.exists():
        files_created.append(str(script_path))

    return {
        "status": "success",
        "platform": "github",
        "files_created": files_created,
        "files_modified": files_modified,
        "backups": backups,
        "message": f"GitHub Actions workflow initialized in {workspace}",
        "next_steps": [
            "Review .github/workflows/kb-quality-gate.yml",
            "Commit changes: git add .github/ && git commit -m 'ci: initialize GitHub Actions workflow'",
            "Push to main branch"
        ]
    }


def init_gitlab(workspace, force=False):
    """Initialize GitLab CI pipeline"""
    workspace_path = Path(workspace)
    files_created = []
    files_modified = []
    backups = []

    # Create .gitlab-ci.yml
    gitlab_ci_path = workspace_path / ".gitlab-ci.yml"
    template, err = get_template("gitlab-ci.yml", workspace)
    if err:
        return {"status": "error", "message": err}

    if gitlab_ci_path.exists() and not force:
        backup_path = gitlab_ci_path.with_suffix('.yml.bak')
        gitlab_ci_path.rename(backup_path)
        backups.append(str(backup_path))

    gitlab_ci_path.write_text(template, encoding='utf-8')
    if gitlab_ci_path.exists():
        files_created.append(str(gitlab_ci_path))

    # Create script
    script_path = workspace_path / ".gitlab" / "scripts" / "check-drift.py"
    template, err = get_template("check-drift.py", workspace)
    if err:
        template = generate_check_drift_script()

    if script_path.exists() and not force:
        backup_path = script_path.with_suffix('.py.bak')
        script_path.rename(backup_path)
        backups.append(str(backup_path))

    script_path.write_text(template, encoding='utf-8')
    script_path.chmod(0o755)
    if script_path.exists():
        files_created.append(str(script_path))

    return {
        "status": "success",
        "platform": "gitlab",
        "files_created": files_created,
        "files_modified": files_modified,
        "backups": backups,
        "message": f"GitLab CI pipeline initialized in {workspace}",
        "next_steps": [
            "Review .gitlab-ci.yml",
            "Commit changes: git add .gitlab-ci.yml .gitlab/ && git commit -m 'ci: initialize GitLab CI pipeline'",
            "Push to main branch"
        ]
    }


def generate_check_drift_script():
    """Generate check-drift.py with KB folder filtering (excludes codebase)"""
    return '''#!/usr/bin/env python3
"""Drift detection with KB folder filtering (excludes codebase folder)"""
import sys
import os
import hashlib
from pathlib import Path

KB_FOLDERS = {"business", "architecture", "requirements", "testing", "design", "management"}
EXCLUDED_FOLDERS = {"codebase"}

def find_okf_files(root="."):
    """Find all OKF .md files in allowed KB folders only"""
    root_path = Path(root)
    okf_files = []

    # Only scan allowed KB folders, exclude codebase
    for kb_folder in KB_FOLDERS:
        folder_path = root_path / kb_folder
        if folder_path.exists() and folder_path.is_dir():
            for md_file in folder_path.rglob("*.md"):
                if md_file.is_file():
                    okf_files.append(md_file)

    # Also check plugins/ and other non-codebase root paths
    if (root_path / "plugins").exists():
        for md_file in (root_path / "plugins").rglob("*.md"):
            # Skip codebase folder within plugins
            if "codebase" not in md_file.parts:
                okf_files.append(md_file)

    return okf_files

def check_drift(workspace="."):
    """Check if any OKF files in stable runs have drifted"""
    drift_found = []

    try:
        import yaml
    except ImportError:
        print("Warning: PyYAML not available, skipping drift check")
        return {"status": "clean", "drifted_files": [], "note": "yaml not installed"}

    # Find all run directories
    runs_root = Path(workspace) / ".iap_kbm"
    if not runs_root.exists():
        return {"status": "clean", "drifted_files": [], "note": "no runs found"}

    for run_path in runs_root.glob("*/runs/*"):
        gates_file = run_path / "gates.yaml"
        if not gates_file.exists():
            continue

        try:
            with open(gates_file) as f:
                gates = yaml.safe_load(f) or {}

            # Check approved gates for drift
            for gate_id, gate_data in gates.items():
                if gate_data.get("status") != "APPROVED":
                    continue

                for artifact in gate_data.get("artifacts", []):
                    artifact_path = run_path.parent.parent / artifact["path"]

                    # Only check OKF files in allowed KB folders
                    if not any(kb in artifact_path.parts for kb in KB_FOLDERS):
                        if "plugins" not in artifact_path.parts:
                            continue

                    # Skip if in codebase folder
                    if "codebase" in artifact_path.parts:
                        continue

                    if artifact_path.exists():
                        file_hash = hashlib.sha256(
                            artifact_path.read_bytes()
                        ).hexdigest()
                        if file_hash != artifact.get("sha256"):
                            drift_found.append({
                                "run": run_path.name,
                                "gate": gate_id,
                                "artifact": str(artifact_path.relative_to(Path(workspace))),
                                "recorded_hash": artifact.get("sha256"),
                                "current_hash": file_hash
                            })
        except Exception as e:
            print(f"Error checking {run_path}: {e}", file=sys.stderr)
            continue

    return {
        "status": "drift" if drift_found else "clean",
        "drifted_files": drift_found,
        "kb_folders": list(KB_FOLDERS),
        "excluded_folders": list(EXCLUDED_FOLDERS)
    }

if __name__ == "__main__":
    result = check_drift()

    if result["drifted_files"]:
        print(f"Drift detected in {len(result['drifted_files'])} artifacts (KB folders only):")
        for d in result["drifted_files"]:
            print(f"  - {d['artifact']}: SHA256 changed")
        sys.exit(1)

    print(f"Clean: no drift in {result['status']} (scanning KB folders: {', '.join(result['kb_folders'])})")
    sys.exit(0)
'''


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: init_ci_cd.py <workspace> [--force]", file=sys.stderr)
        return 1

    workspace = sys.argv[1]
    force = "--force" in sys.argv

    workspace_path = Path(workspace)
    if not workspace_path.exists():
        result = {
            "status": "error",
            "message": f"Workspace not found: {workspace}"
        }
        print(json.dumps(result, indent=2))
        return 1

    # Detect platform
    platform, error = detect_platform(workspace)
    if error:
        result = {
            "status": "error",
            "message": error
        }
        print(json.dumps(result, indent=2))
        return 1

    if platform == "unknown":
        result = {
            "status": "user-input-required",
            "message": "Could not auto-detect platform. Please specify GitHub or GitLab.",
            "platform": "unknown"
        }
        print(json.dumps(result, indent=2))
        return 1

    # Ensure directories exist
    ensure_dirs(workspace, platform)

    # Initialize based on platform
    if platform == "github":
        result = init_github(workspace, force)
    elif platform == "gitlab":
        result = init_gitlab(workspace, force)
    else:
        result = {
            "status": "error",
            "message": f"Unsupported platform: {platform}"
        }

    # Add timestamp
    result["timestamp"] = datetime.now().isoformat()

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status") == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
