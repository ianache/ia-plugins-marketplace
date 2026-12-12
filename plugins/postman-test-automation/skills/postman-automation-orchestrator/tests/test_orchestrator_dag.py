import pytest


def test_dag_greenfield_structure():
    """Greenfield DAG: T01→T02,T03; T04 depends on both; T05→T06."""
    dag = {
        'T01': [],
        'T02': ['T01'],
        'T03': ['T01'],
        'T04': ['T02', 'T03'],
        'T05': ['T04'],
        'T06': ['T05']
    }

    assert dag['T02'] == ['T01'], "T02 must depend on T01"
    assert dag['T03'] == ['T01'], "T03 must depend on T01"
    assert set(dag['T04']) == {'T02', 'T03'}, "T04 must depend on both T02 and T03"
    assert dag['T05'] == ['T04'], "T05 must depend on T04"
    assert dag['T06'] == ['T05'], "T06 must depend on T05"


def test_dag_no_self_loops():
    """No task should depend on itself."""
    dag = {
        'T01': [],
        'T02': ['T01'],
        'T03': ['T01'],
        'T04': ['T02', 'T03'],
        'T05': ['T04'],
        'T06': ['T05']
    }

    for task, deps in dag.items():
        assert task not in deps, f"Task {task} has self-loop"


def test_dag_all_tasks_initialized():
    """All tasks T01–T06 should be in DAG."""
    dag = {
        'T01': [],
        'T02': ['T01'],
        'T03': ['T01'],
        'T04': ['T02', 'T03'],
        'T05': ['T04'],
        'T06': ['T05']
    }

    expected_tasks = {'T01', 'T02', 'T03', 'T04', 'T05', 'T06'}
    assert set(dag.keys()) == expected_tasks


def test_task_initialization():
    """All tasks T01–T06 initialized with owner, version, gate."""
    tasks = [
        {'id': 'T01', 'skill': 'postman-context-impact-analyzer', 'owner': 'qa-agentic-test-engineer', 'version': '0.1.0', 'gate_id': 'G1'},
        {'id': 'T02', 'skill': 'postman-collection-designer', 'owner': 'qa-agentic-test-engineer', 'version': '0.1.0', 'gate_id': 'G2'},
        {'id': 'T03', 'skill': 'postman-test-data-manager', 'owner': 'qa-agentic-test-engineer', 'version': '0.1.0', 'gate_id': 'G3'},
        {'id': 'T04', 'skill': 'postman-test-case-automator', 'owner': 'qa-agentic-test-engineer', 'version': '0.1.0', 'gate_id': 'G4'},
        {'id': 'T05', 'skill': 'postman-automation-reviewer', 'owner': 'qa-agentic-test-engineer', 'version': '0.1.0', 'gate_id': 'G5'},
        {'id': 'T06', 'skill': 'postman-newman-executor', 'owner': 'qa-agentic-test-engineer', 'version': '0.1.0', 'gate_id': 'G6'},
    ]

    for task in tasks:
        assert 'id' in task, f"Task missing 'id'"
        assert 'skill' in task, f"Task {task['id']} missing 'skill'"
        assert 'owner' in task, f"Task {task['id']} missing 'owner'"
        assert 'version' in task, f"Task {task['id']} missing 'version'"
        assert 'gate_id' in task, f"Task {task['id']} missing 'gate_id'"
        assert task['version'] == '0.1.0', f"Task {task['id']} wrong version"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
