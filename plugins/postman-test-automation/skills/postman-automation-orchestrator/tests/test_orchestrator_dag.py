import pytest

def test_dag_no_cycles():
    """DAG should have no cycles."""
    dag = {"T01": [], "T02": ["T01"], "T03": ["T01"], "T04": ["T02", "T03"], "T05": ["T04"], "T06": ["T05"]}
    # Simple cycle check: no task should be in its own dependency chain
    for task, deps in dag.items():
        visited = set()
        queue = deps[:]
        while queue:
            current = queue.pop(0)
            if current == task:
                pytest.fail(f"Cycle detected: {task} depends on itself")
            if current not in visited:
                visited.add(current)
                queue.extend(dag.get(current, []))

test_dag_no_cycles()
print("✓ DAG test passed")
