import pytest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).parent.parent

def test_plugin_root_exists():
    """Plugin root directory should exist."""
    assert PLUGIN_ROOT.exists(), f"Plugin root {PLUGIN_ROOT} does not exist"

def test_plugin_manifest_directories_exist():
    """Both .claude-plugin and .codex-plugin directories should exist."""
    assert (PLUGIN_ROOT / ".claude-plugin").exists(), ".claude-plugin directory not found"
    assert (PLUGIN_ROOT / ".codex-plugin").exists(), ".codex-plugin directory not found"

def test_plugin_json_files_exist():
    """Both .claude-plugin/plugin.json and .codex-plugin/plugin.json should exist."""
    assert (PLUGIN_ROOT / ".claude-plugin" / "plugin.json").exists(), ".claude-plugin/plugin.json not found"
    assert (PLUGIN_ROOT / ".codex-plugin" / "plugin.json").exists(), ".codex-plugin/plugin.json not found"

def test_plugin_json_valid_json():
    """plugin.json files should be valid JSON with required fields."""
    import json
    for plugin_dir in [".claude-plugin", ".codex-plugin"]:
        plugin_file = PLUGIN_ROOT / plugin_dir / "plugin.json"
        with open(plugin_file) as f:
            data = json.load(f)
        assert data.get("name") == "postman-test-automation", f"Invalid name in {plugin_dir}/plugin.json"
        assert data.get("version") == "0.1.0", f"Invalid version in {plugin_dir}/plugin.json"
        assert "description" in data, f"Missing description in {plugin_dir}/plugin.json"

def test_documentation_files_exist():
    """All documentation files should exist."""
    docs = ["README.md", "CHANGELOG.md", "DOCUMENTACION.md", "OUTPUT-PATH-POLICY.md", "VALIDATION.md", "COVERAGE-MATRIX.md"]
    for doc in docs:
        assert (PLUGIN_ROOT / doc).exists(), f"{doc} not found"

def test_standards_directory_exists():
    """standards/ directory should exist with OKF-001 copy."""
    standards_dir = PLUGIN_ROOT / "standards"
    assert standards_dir.exists(), "standards/ directory not found"
    okf_file = standards_dir / "STD-OKF-001-v0.4.0-stable.md"
    assert okf_file.exists(), "STD-OKF-001-v0.4.0-stable.md not found in standards/"

def test_assets_directory_exists():
    """assets/ directory should exist with pathmap files."""
    assets_dir = PLUGIN_ROOT / "assets"
    assert assets_dir.exists(), "assets/ directory not found"
    assert (assets_dir / "pathmap.json").exists(), "pathmap.json not found"
    assert (assets_dir / "pathmap.md").exists(), "pathmap.md not found"

def test_pathmap_json_valid():
    """pathmap.json should be valid JSON."""
    import json
    pathmap_file = PLUGIN_ROOT / "assets" / "pathmap.json"
    with open(pathmap_file) as f:
        data = json.load(f)
    assert "artifact_routing" in data, "artifact_routing not in pathmap.json"
    assert "run_artifacts" in data, "run_artifacts not in pathmap.json"

def test_gitignore_exists():
    """.gitignore should exist."""
    assert (PLUGIN_ROOT / ".gitignore").exists(), ".gitignore not found"

def test_skills_directory_exists():
    """skills/ directory should exist."""
    assert (PLUGIN_ROOT / "skills").exists(), "skills/ directory not found"

def test_tests_directory_exists():
    """tests/ directory with integration/ subdirectory should exist."""
    assert (PLUGIN_ROOT / "tests").exists(), "tests/ directory not found"
    assert (PLUGIN_ROOT / "tests" / "integration").exists(), "tests/integration/ directory not found"

def test_scripts_init_exists():
    """scripts/__init__.py should exist."""
    assert (PLUGIN_ROOT / "scripts" / "__init__.py").exists(), "scripts/__init__.py not found"
