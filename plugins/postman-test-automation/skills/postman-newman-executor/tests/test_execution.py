import pytest
import json


class NewmanValidator:
    @staticmethod
    def is_valid_newman_output(output):
        """Check if Newman output is valid JSON."""
        try:
            data = json.loads(output) if isinstance(output, str) else output
            return 'run' in data and 'stats' in data['run']
        except:
            return False

    @staticmethod
    def normalize_results(newman_json, run_id, test_run_id):
        """Convert Newman JSON to normalized format."""
        if not isinstance(newman_json, dict):
            return None

        normalized = {
            "run_id": run_id,
            "test_run_id": test_run_id,
            "results": [],
            "summary": {}
        }

        if 'run' in newman_json and 'executions' in newman_json['run']:
            executions = newman_json['run']['executions']
            normalized['results'] = [{"execution": str(e)} for e in executions[:2]]

        return normalized


def test_newman_output_valid_json():
    """Newman output is valid JSON."""
    newman_output = '{"run": {"stats": {"tests": {"total": 15, "failed": 0}}}}'
    assert NewmanValidator.is_valid_newman_output(newman_output)


def test_normalization_produces_run_id():
    """Normalized results contain run_id."""
    newman_json = {"run": {"executions": []}}
    result = NewmanValidator.normalize_results(newman_json, "RUN-20261211-001", "uuid-123")
    assert result["run_id"] == "RUN-20261211-001"


def test_normalization_contains_results():
    """Normalized results contain results array."""
    newman_json = {"run": {"executions": [{"id": "req_001"}, {"id": "req_002"}]}}
    result = NewmanValidator.normalize_results(newman_json, "RUN-20261211-001", "uuid-123")
    assert isinstance(result["results"], list)
    assert len(result["results"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
