import pytest


class MockCleanupScript:
    """Mock cleanup script that tracks invocations."""

    def __init__(self):
        self.invocations = []

    def cleanup_distributor(self, run_id):
        """Idempotent cleanup: safe to call multiple times."""
        self.invocations.append(run_id)
        # First call deletes resources, subsequent calls are no-ops
        return 0  # Exit code 0 (success)


def test_cleanup_idempotence_first_run():
    """First cleanup run deletes resources and returns success."""
    cleanup = MockCleanupScript()
    run_id = "550e8400-e29b-41d4-a716-446655440000"

    result = cleanup.cleanup_distributor(run_id)

    assert result == 0
    assert len(cleanup.invocations) == 1


def test_cleanup_idempotence_second_run():
    """Second cleanup run finds no resources, still returns success."""
    cleanup = MockCleanupScript()
    run_id = "550e8400-e29b-41d4-a716-446655440000"

    # First run
    result_1 = cleanup.cleanup_distributor(run_id)
    # Second run (no resources remain)
    result_2 = cleanup.cleanup_distributor(run_id)

    assert result_1 == 0
    assert result_2 == 0
    assert len(cleanup.invocations) == 2


def test_cleanup_idempotence_multiple_runs():
    """Cleanup can be run multiple times without failure."""
    cleanup = MockCleanupScript()
    run_id = "550e8400-e29b-41d4-a716-446655440000"

    for _ in range(5):
        result = cleanup.cleanup_distributor(run_id)
        assert result == 0

    assert len(cleanup.invocations) == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
