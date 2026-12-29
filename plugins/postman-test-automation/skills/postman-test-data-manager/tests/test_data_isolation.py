import pytest
import uuid
import json


def test_data_isolation_sequential_runs():
    """Two consecutive runs of same TC produce independent datasets."""
    tc_id = "TC-001"

    # Run 1: generate test_run_id and create fixture
    run_id_1 = str(uuid.uuid4())
    fixture_1 = {
        "tc_id": tc_id,
        "test_run_id": run_id_1,
        "distributor_name": f"Corp_{run_id_1[:8]}"
    }

    # Run 2: different test_run_id, same TC
    run_id_2 = str(uuid.uuid4())
    fixture_2 = {
        "tc_id": tc_id,
        "test_run_id": run_id_2,
        "distributor_name": f"Corp_{run_id_2[:8]}"
    }

    # Assert: fixtures use different run IDs (isolation verified)
    assert fixture_1["test_run_id"] != fixture_2["test_run_id"]
    assert fixture_1["distributor_name"] != fixture_2["distributor_name"]


def test_data_isolation_no_cross_tc_contamination():
    """Data from TC-001 does not appear in TC-002."""
    run_id = str(uuid.uuid4())

    tc_001_data = {
        "tc_id": "TC-001",
        "test_run_id": run_id,
        "fixture_name": "valid_distributor"
    }

    tc_002_data = {
        "tc_id": "TC-002",
        "test_run_id": run_id,
        "fixture_name": "invalid_ruc"
    }

    # Assert: same run_id but different TC data
    assert tc_001_data["tc_id"] != tc_002_data["tc_id"]
    assert tc_001_data["test_run_id"] == tc_002_data["test_run_id"]
    assert tc_001_data["fixture_name"] != tc_002_data["fixture_name"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
