import pytest
import tempfile
from pathlib import Path


@pytest.fixture
def tmp_plugin_dir():
    """Temporary directory for test artifacts."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_fdt():
    """Minimal FDT for testing."""
    return {
        "type": "FDT",
        "id": "FDT-001",
        "title": "Register Distributor",
        "functionalities": [{
            "fdt_id": "FDT-001",
            "endpoint": "/distributors",
            "method": "POST",
            "description": "Register a new distributor"
        }]
    }


@pytest.fixture
def sample_tc():
    """Minimal TC for testing."""
    return {
        "type": "TC",
        "id": "TC-001",
        "title": "Register distributor (success)",
        "fdt_ref": "FDT-001",
        "cases": [{
            "case_id": "TC-001-01",
            "oracle": "status 201"
        }]
    }
