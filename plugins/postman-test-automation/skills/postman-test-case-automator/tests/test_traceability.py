import pytest


class TraceabilityValidator:
    """Validates TC-Request mapping completeness."""

    @staticmethod
    def all_tcs_have_requests(tc_list, mapping):
        """Every TC has corresponding requests in mapping."""
        tc_ids = [tc['id'] for tc in tc_list]
        mapped_ids = [entry['tc_id'] for entry in mapping]

        for tc_id in tc_ids:
            if tc_id not in mapped_ids:
                return False
        return True

    @staticmethod
    def all_phases_present(requests):
        """TC has all SEVT phases."""
        phases = set(req['phase'] for req in requests)
        required = {'Setup', 'Execute', 'Verify', 'Teardown'}
        return required.issubset(phases)


def test_tc_mapping_completeness():
    """All TCs have entries in mapping."""
    tc_list = [
        {"id": "TC-001", "title": "Register distributor (success)"},
        {"id": "TC-002", "title": "Register distributor (invalid RUC)"}
    ]

    mapping = [
        {"tc_id": "TC-001", "requests": []},
        {"tc_id": "TC-002", "requests": []}
    ]

    assert TraceabilityValidator.all_tcs_have_requests(tc_list, mapping)


def test_all_sevt_phases_present():
    """Each TC request entry has all SEVT phases."""
    requests = [
        {"phase": "Setup", "request_id": "req_setup"},
        {"phase": "Execute", "request_id": "req_execute"},
        {"phase": "Verify", "request_id": "req_verify"},
        {"phase": "Teardown", "request_id": "req_teardown"}
    ]

    assert TraceabilityValidator.all_phases_present(requests)


def test_sevt_phases_incomplete():
    """Missing Verify phase detected."""
    requests = [
        {"phase": "Setup", "request_id": "req_setup"},
        {"phase": "Execute", "request_id": "req_execute"},
        {"phase": "Teardown", "request_id": "req_teardown"}
        # Missing Verify
    ]

    assert not TraceabilityValidator.all_phases_present(requests)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
