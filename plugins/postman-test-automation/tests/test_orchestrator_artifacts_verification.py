#!/usr/bin/env python3
"""Verificacion simple de que el orchestrator genera artefactos STD-RUN-001."""
import tempfile
import subprocess
import sys
from pathlib import Path


def test_orchestrator_generates_all_artifacts():
    """Verify orchestrator generates run.yaml, plan.yaml, gates.yaml, ledger.yaml, events.jsonl"""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)

        # Execute workflow.py init
        result = subprocess.run(
            [sys.executable, 'scripts/workflow.py', 'init',
             '--workspace', str(tmppath),
             '--run-id', 'test-artifacts',
             '--scenario', 'greenfield',
             '--microservice', 'test-service'],
            cwd=Path(__file__).resolve().parents[1],  # plugins/postman-test-automation/
            capture_output=True,
            text=True
        )

        assert result.returncode == 0, "workflow.py failed: " + result.stderr

        # Check all required artifacts exist
        run_dir = tmppath / '.iap_kbm' / 'postman-test-automation' / 'runs' / 'test-artifacts'
        assert run_dir.exists(), "Run directory not created: " + str(run_dir)

        required_files = {
            'run.yaml': 'STD-RUN-001 root metadata',
            'plan.yaml': 'Task DAG and gates plan',
            'gates.yaml': 'HIL gate structure',
            'ledger.yaml': 'Task tracking ledger',
            'events.jsonl': 'Event timeline',
        }

        for filename, description in required_files.items():
            filepath = run_dir / filename
            assert filepath.exists(), filename + " not found (" + description + "): " + str(filepath)
            assert filepath.stat().st_size > 0, filename + " is empty"

        # Check subdirectories
        assert (run_dir / 'tasks').exists(), "tasks/ directory not created"
        assert (run_dir / 'gates').exists(), "gates/ directory not created"

        return True


def test_skill_generates_okf_document():
    """Verify skill executor generates OKF-001 document in correct path"""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills' / 'postman-context-impact-analyzer'))

    from executor import execute_tc_analysis

    with tempfile.TemporaryDirectory() as tmpdir:
        # Execute skill
        output_path = execute_tc_analysis('test-orch-001', 'test-svc', {'base_url': 'http://test'}, tmpdir)

        # Verify file exists and is not empty
        assert Path(output_path).exists(), "Generated file not found: " + output_path
        assert Path(output_path).stat().st_size > 0, "Generated file is empty: " + output_path

        # Verify path matches expected routing per pathmap.json
        # Route: .iap_kbm/postman-test-automation/runs/<run-id>/tasks/T01/automation-context.yaml
        normalized_path = output_path.replace('\\', '/')
        expected_path_part = '.iap_kbm/postman-test-automation/runs/test-orch-001/tasks/T01'
        assert expected_path_part in normalized_path, "Path doesn't match pathmap.json routing: " + output_path

        # Verify frontmatter and content
        with open(output_path) as f:
            content = f.read()

        # Check OKF-001 structure
        assert '---' in content[:20], "Missing OKF frontmatter start"
        assert 'type: TC-ANALYSIS' in content, "Missing type field"
        assert 'run_id: test-orch-001' in content, "Missing run_id"
        assert 'microservice: test-svc' in content, "Missing microservice"
        assert 'status: draft' in content, "Missing status field"

        return True


def test_validate_okf_script_works():
    """Verify validate.py script correctly delegates to validate_okf.py"""
    validate_script = Path(__file__).resolve().parents[1] / 'skills' / 'postman-automation-orchestrator' / 'scripts' / 'validate.py'
    assert validate_script.exists(), "validate.py not found: " + str(validate_script)

    # Test --help
    result = subprocess.run(
        [sys.executable, str(validate_script), '--help'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, "validate.py --help failed: " + result.stderr
    assert 'STD-OKF-001' in result.stdout or 'OKF' in result.stdout, "validate.py doesn't mention OKF"

    return True


if __name__ == '__main__':
    tests = [
        ('Orchestrator generates all artifacts', test_orchestrator_generates_all_artifacts),
        ('Skill generates OKF document', test_skill_generates_okf_document),
        ('Validate OKF script works', test_validate_okf_script_works),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            test_func()
            print("[PASS] " + name)
            passed += 1
        except AssertionError as e:
            print("[FAIL] " + name + ": " + str(e))
            failed += 1
        except Exception as e:
            print("[ERROR] " + name + ": " + str(e))
            failed += 1

    print("")
    print("Results: {} passed, {} failed".format(passed, failed))
    sys.exit(0 if failed == 0 else 1)
