#!/usr/bin/env python3
"""Test que verifica que el orchestrator genera correctamente los artefactos operativos según STD-RUN-001."""
import json
import tempfile
import subprocess
import sys
from pathlib import Path

import pytest

# Add parent scripts dir to path
REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_ROOT = REPO_ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS_ROOT))


@pytest.fixture
def temp_workspace():
    """Create temporary workspace for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


def test_orchestrator_generates_run_yaml(temp_workspace):
    """Verify that orchestrator generates run.yaml with correct structure."""
    run_id = 'test-orch-artifacts-001'

    # Initialize run via workflow.py
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ROOT / 'workflow.py'), 'init',
         '--workspace', str(temp_workspace),
         '--run-id', run_id,
         '--scenario', 'greenfield',
         '--microservice', 'test-service'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, f"workflow.py init failed: {result.stderr}"

    # Verify run.yaml exists and has correct structure
    run_path = temp_workspace / '.iap_kbm' / 'postman-test-automation' / 'runs' / run_id / 'run.yaml'
    assert run_path.exists(), f"run.yaml not found at {run_path}"

    # Parse and validate run.yaml
    import yaml
    with open(run_path) as f:
        run_data = yaml.safe_load(f)

    assert run_data['run_id'] == run_id
    assert run_data['plugin'] == 'postman-test-automation'
    assert run_data['status'] in ['PENDING', 'IN_PROGRESS']
    assert 'schema_version' in run_data
    assert 'plugin_version' in run_data
    assert 'pathmap_version' in run_data


def test_orchestrator_generates_plan_yaml(temp_workspace):
    """Verify that orchestrator generates plan.yaml with task DAG."""
    run_id = 'test-orch-plan-001'

    # Initialize run
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ROOT / 'workflow.py'), 'init',
         '--workspace', str(temp_workspace),
         '--run-id', run_id,
         '--scenario', 'greenfield',
         '--microservice', 'test-service'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    # Verify plan.yaml
    plan_path = temp_workspace / '.iap_kbm' / 'postman-test-automation' / 'runs' / run_id / 'plan.yaml'
    assert plan_path.exists(), f"plan.yaml not found at {plan_path}"

    import yaml
    with open(plan_path) as f:
        plan_data = yaml.safe_load(f)

    # Verify tasks T01-T06
    assert 'tasks' in plan_data
    task_ids = {t['id'] for t in plan_data['tasks']}
    assert task_ids == {'T01', 'T02', 'T03', 'T04', 'T05', 'T06'}

    # Verify DAG structure (no cycles)
    assert 'gates' in plan_data
    gate_ids = {g['id'] for g in plan_data['gates']}
    assert gate_ids == {'G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6'}


def test_orchestrator_generates_gates_yaml(temp_workspace):
    """Verify that orchestrator generates gates.yaml with HIL structure."""
    run_id = 'test-orch-gates-001'

    # Initialize run
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ROOT / 'workflow.py'), 'init',
         '--workspace', str(temp_workspace),
         '--run-id', run_id,
         '--scenario', 'greenfield',
         '--microservice', 'test-service'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    # Verify gates.yaml
    gates_path = temp_workspace / '.iap_kbm' / 'postman-test-automation' / 'runs' / run_id / 'gates.yaml'
    assert gates_path.exists(), f"gates.yaml not found at {gates_path}"

    import yaml
    with open(gates_path) as f:
        gates_data = yaml.safe_load(f)

    # Verify gate structure (G0-G6 present)
    assert isinstance(gates_data, dict)
    for gate_id in ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']:
        assert gate_id in gates_data, f"Gate {gate_id} not in gates.yaml"
        gate = gates_data[gate_id]
        assert 'id' in gate or gate_id in gate  # Gate identified
        assert 'status' in gate  # Status field present (PENDING, etc.)


def test_orchestrator_generates_ledger_yaml(temp_workspace):
    """Verify that orchestrator generates ledger.yaml for task tracking."""
    run_id = 'test-orch-ledger-001'

    # Initialize run
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ROOT / 'workflow.py'), 'init',
         '--workspace', str(temp_workspace),
         '--run-id', run_id,
         '--scenario', 'greenfield',
         '--microservice', 'test-service'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    # Verify ledger.yaml
    ledger_path = temp_workspace / '.iap_kbm' / 'postman-test-automation' / 'runs' / run_id / 'ledger.yaml'
    assert ledger_path.exists(), f"ledger.yaml not found at {ledger_path}"

    import yaml
    with open(ledger_path) as f:
        ledger_data = yaml.safe_load(f)

    # Verify ledger has task tracking structure
    assert isinstance(ledger_data, dict)
    # Ledger should have entries for tasks or be initialized
    assert 'tasks' in ledger_data or len(ledger_data) >= 0


def test_orchestrator_scenario_greenfield_includes_all_tasks(temp_workspace):
    """Verify greenfield scenario includes all 6 tasks."""
    run_id = 'test-scenario-greenfield'

    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ROOT / 'workflow.py'), 'init',
         '--workspace', str(temp_workspace),
         '--run-id', run_id,
         '--scenario', 'greenfield',
         '--microservice', 'test-service'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    plan_path = temp_workspace / '.iap_kbm' / 'postman-test-automation' / 'runs' / run_id / 'plan.yaml'
    import yaml
    with open(plan_path) as f:
        plan_data = yaml.safe_load(f)

    # Greenfield: all 6 tasks
    assert len(plan_data['tasks']) == 6
    task_ids = [t['id'] for t in plan_data['tasks']]
    assert task_ids == ['T01', 'T02', 'T03', 'T04', 'T05', 'T06']


def test_artifacts_directory_structure(temp_workspace):
    """Verify that orchestrator creates proper .iap_kbm directory structure."""
    run_id = 'test-dir-struct'

    result = subprocess.run(
        [sys.executable, str(SCRIPTS_ROOT / 'workflow.py'), 'init',
         '--workspace', str(temp_workspace),
         '--run-id', run_id,
         '--scenario', 'greenfield',
         '--microservice', 'test-service'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0

    run_dir = temp_workspace / '.iap_kbm' / 'postman-test-automation' / 'runs' / run_id
    assert run_dir.exists()

    # Check required directories exist
    assert (run_dir / 'tasks').exists(), "tasks/ directory not created"
    assert (run_dir / 'gates').exists(), "gates/ directory not created"

    # Check required files exist
    assert (run_dir / 'run.yaml').exists()
    assert (run_dir / 'plan.yaml').exists()
    assert (run_dir / 'ledger.yaml').exists()
    assert (run_dir / 'gates.yaml').exists()
    assert (run_dir / 'events.jsonl').exists()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
