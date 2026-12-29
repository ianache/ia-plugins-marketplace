import pytest
import re


class PiiValidator:
    """Validates that test data does not contain hardcoded PII."""

    # Patterns for common PII
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    PHONE_PATTERN = re.compile(r'\+?1?[\s.-]?\(?[2-9]\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{4}')

    # Allowed test domains/patterns
    ALLOWED_DOMAINS = ['testdata.local', 'test.local', '@example.com']

    @staticmethod
    def is_allowed_email(email):
        """Check if email is test/fake email."""
        for domain in PiiValidator.ALLOWED_DOMAINS:
            if domain in email.lower():
                return True
        return False

    @staticmethod
    def has_real_pii(data_str):
        """Check if data contains real PII (not masked/synthetic)."""
        # Find emails
        emails = PiiValidator.EMAIL_PATTERN.findall(data_str)
        for email in emails:
            if not PiiValidator.is_allowed_email(email):
                return True

        # Phone numbers in real format (not test format)
        phones = PiiValidator.PHONE_PATTERN.findall(data_str)
        if phones:
            # If we find phone patterns outside of test context, flag as PII
            return True

        return False


def test_fixture_no_real_email():
    """Test fixture uses synthetic/masked email, not real."""
    fixture = {
        "email": "test.distributor.001@testdata.local",
        "name": "Corp Name"
    }

    fixture_str = str(fixture)
    assert not PiiValidator.has_real_pii(fixture_str)


def test_fixture_rejects_real_email():
    """Real email detected as PII."""
    fixture = {
        "email": "alice@company.com",  # Real domain
        "name": "Alice Corp"
    }

    fixture_str = str(fixture)
    assert PiiValidator.has_real_pii(fixture_str)


def test_fixture_no_real_phone():
    """Test fixture uses synthetic phone, not real."""
    fixture = {
        "phone": "+1-555-TEST-0001",  # Test format
        "email": "test@testdata.local"
    }

    fixture_str = str(fixture)
    assert not PiiValidator.has_real_pii(fixture_str)


def test_multiple_fixtures_all_masked():
    """All fixtures in manifest use masked/synthetic data."""
    fixtures = [
        {"email": "test.001@testdata.local", "phone": "+1-555-0001"},
        {"email": "test.002@testdata.local", "phone": "+1-555-0002"},
        {"email": "test.003@testdata.local", "phone": "+1-555-0003"}
    ]

    for fixture in fixtures:
        assert not PiiValidator.has_real_pii(str(fixture))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
