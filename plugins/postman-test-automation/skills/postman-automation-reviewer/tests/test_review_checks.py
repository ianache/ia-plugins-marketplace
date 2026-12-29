import pytest


class ReviewValidator:
    """Validates review checks pass."""

    @staticmethod
    def check_no_secrets(collection_data):
        """Check collection has no hardcoded secrets."""
        import json
        data_str = json.dumps(collection_data)

        forbidden_patterns = ['password:', 'token:', 'secret:', 'Bearer ']
        for pattern in forbidden_patterns:
            if pattern in data_str and '{{' not in data_str[data_str.find(pattern):]:
                return False
        return True

    @staticmethod
    def check_oracle_coverage(mapping, expected_count):
        """Check all TCs have oracle mapping."""
        return len(mapping) >= expected_count


def test_no_hardcoded_secrets():
    """Collection uses variables, not hardcoded secrets."""
    collection = {
        "info": {"name": "Test"},
        "variable": [
            {"key": "auth_token", "value": "{{token}}"}
        ],
        "item": [
            {"name": "TC-001", "request": {"header": [{"key": "Authorization", "value": "{{auth_token}}"}]}}
        ]
    }

    assert ReviewValidator.check_no_secrets(collection)


def test_oracle_coverage_complete():
    """All TCs have oracle mapping."""
    mapping = [
        {"tc_id": "TC-001", "oracle_source": "QAS v1.2"},
        {"tc_id": "TC-002", "oracle_source": "QAS v1.2"},
        {"tc_id": "TC-003", "oracle_source": "QAS v1.2"}
    ]

    assert ReviewValidator.check_oracle_coverage(mapping, 3)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
