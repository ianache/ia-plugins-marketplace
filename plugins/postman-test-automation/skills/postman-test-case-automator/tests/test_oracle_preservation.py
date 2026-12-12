import pytest
import json


class OracleValidator:
    """Validates that oracles from TC are preserved in Collection Assertions."""

    @staticmethod
    def extract_assertions_from_tests_script(tests_script):
        """Extract assertions from Postman Tests script."""
        assertions = []
        for line in tests_script.split('\n'):
            if 'pm.test' in line:
                # Extract test description
                start = line.find('"') + 1
                end = line.rfind('"')
                if start > 0 and end > start:
                    assertions.append(line[start:end])
        return assertions

    @staticmethod
    def oracle_in_assertions(oracle, assertions):
        """Check if oracle concept is present in assertions."""
        for assertion in assertions:
            if oracle.lower() in assertion.lower():
                return True
        return False


def test_oracle_status_200_preserved():
    """Oracle 'Status 200' is preserved in Assertions."""
    tc_oracle = "Status code 200"

    tests_script = """
    pm.test("Status code 200", function() {
      pm.response.to.have.status(200);
    });
    """

    assertions = OracleValidator.extract_assertions_from_tests_script(tests_script)
    assert OracleValidator.oracle_in_assertions(tc_oracle, assertions)


def test_oracle_response_id_preserved():
    """Oracle 'Response contains id' is preserved."""
    tc_oracle = "Response contains id"

    tests_script = """
    pm.test("Response has id", function() {
      pm.expect(pm.response.json()).to.have.property('id');
    });
    """

    assertions = OracleValidator.extract_assertions_from_tests_script(tests_script)
    assert OracleValidator.oracle_in_assertions("id", assertions)


def test_multiple_oracles_all_covered():
    """All oracles in TC are covered by assertions."""
    # Assertions should cover these oracle keywords
    expected_assertions = [
        "Status code 200",
        "Response contains id",
        "ID is UUID format"
    ]

    tests_script = """
    pm.test("Status code 200", function() { pm.response.to.have.status(200); });
    pm.test("Response contains id", function() { pm.expect(pm.response.json()).to.have.property('id'); });
    pm.test("ID is UUID format", function() { pm.expect(/^[0-9a-f]{8}-/.test(pm.response.json().id)).to.be.true; });
    """

    assertions = OracleValidator.extract_assertions_from_tests_script(tests_script)

    for expected in expected_assertions:
        assert expected in assertions


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
