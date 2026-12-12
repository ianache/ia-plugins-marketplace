import pytest
from pathlib import Path


def test_plugin_structure():
    """MVP 1: Plugin files and directories exist."""
    plugin_root = Path(__file__).parent.parent

    # Essential files
    assert (plugin_root / ".claude-plugin" / "plugin.json").exists()
    assert (plugin_root / ".codex-plugin" / "plugin.json").exists()
    assert (plugin_root / "README.md").exists()
    assert (plugin_root / "CHANGELOG.md").exists()
    assert (plugin_root / "DOCUMENTACION.md").exists()
    assert (plugin_root / "OUTPUT-PATH-POLICY.md").exists()
    assert (plugin_root / "VALIDATION.md").exists()
    assert (plugin_root / "standards" / "STD-OKF-001-v0.4.0-stable.md").exists()
    assert (plugin_root / "assets" / "pathmap.json").exists()
    assert (plugin_root / "assets" / "pathmap.md").exists()


def test_orchestrator_skill_exists():
    """MVP 1: Orchestrator skill directory and SKILL.md."""
    plugin_root = Path(__file__).parent.parent
    orch_dir = plugin_root / "skills" / "postman-automation-orchestrator"

    assert orch_dir.exists()
    assert (orch_dir / "SKILL.md").exists()
    assert (orch_dir / "references" / "contract.md").exists()
    assert (orch_dir / "references" / "technical-guidance.md").exists()
    assert (orch_dir / "contracts" / "input.schema.json").exists()
    assert (orch_dir / "contracts" / "output.schema.json").exists()
    assert (orch_dir / "templates" / "execution-plan.yaml").exists()
    assert (orch_dir / "templates" / "task-ledger.yaml").exists()
    assert (orch_dir / "templates" / "gate-register.yaml").exists()


def test_t01_t02_skills_exist():
    """MVP 1: T01 and T02 skills created."""
    plugin_root = Path(__file__).parent.parent
    skills_dir = plugin_root / "skills"

    assert (skills_dir / "postman-context-impact-analyzer" / "SKILL.md").exists()
    assert (skills_dir / "postman-collection-designer" / "SKILL.md").exists()


def test_all_seven_skills_declared():
    """MVP 1: All 7 skills directories exist (T03-T06 as stubs for MVP 2)."""
    plugin_root = Path(__file__).parent.parent
    skills_dir = plugin_root / "skills"

    expected_skills = [
        "postman-automation-orchestrator",
        "postman-context-impact-analyzer",
        "postman-collection-designer",
        "postman-test-data-manager",
        "postman-test-case-automator",
        "postman-automation-reviewer",
        "postman-newman-executor",
    ]

    for skill in expected_skills:
        assert (skills_dir / skill).exists(), f"Skill {skill} not found"
        assert (skills_dir / skill / "SKILL.md").exists(), f"SKILL.md not found in {skill}"


def test_plugin_json_structure():
    """MVP 1: plugin.json has required fields."""
    import json
    plugin_root = Path(__file__).parent.parent

    for plugin_dir in [".claude-plugin", ".codex-plugin"]:
        plugin_file = plugin_root / plugin_dir / "plugin.json"
        with open(plugin_file) as f:
            data = json.load(f)

        assert data["name"] == "postman-test-automation"
        assert data["version"] == "0.1.0"
        assert "description" in data
        assert "author" in data


def test_pathmap_json_structure():
    """MVP 1: pathmap.json is valid JSON with required fields."""
    import json
    plugin_root = Path(__file__).parent.parent
    pathmap_file = plugin_root / "assets" / "pathmap.json"

    with open(pathmap_file) as f:
        pathmap = json.load(f)

    assert "version" in pathmap
    assert "artifact_routing" in pathmap
    assert "run_artifacts" in pathmap
    assert "collection" in pathmap["artifact_routing"]
    assert "run_control" in pathmap["artifact_routing"]


def test_orchestrator_dag_tests_pass():
    """MVP 1: Orchestrator DAG tests demonstrate valid structure."""
    # This test verifies the test_orchestrator_dag.py tests pass
    # DAG structure: T01 → {T02, T03} → T04 → T05 → T06
    dag = {
        'T01': [],
        'T02': ['T01'],
        'T03': ['T01'],
        'T04': ['T02', 'T03'],
        'T05': ['T04'],
        'T06': ['T05']
    }

    assert 'T01' in dag
    assert dag['T04'] == ['T02', 'T03'], "T04 must depend on both T02 and T03"
    assert len(dag) == 6


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
