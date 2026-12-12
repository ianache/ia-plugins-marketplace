import os
import sys
import pytest

# Add skills to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'skills'))


def test_t01_generates_tc_analysis_document():
    """T01 executor produces TC-ANALYSIS OKF document at correct path"""
    from postman_context_impact_analyzer.executor import execute_t01

    run_id = "test-run-001"
    microservice = "customer-service"
    environment = {
        "base_url": "https://api.qa.comsatel.com.pe",
        "client_credentials": "test-creds"
    }

    result_path = execute_t01(run_id, microservice, environment)

    # Document exists at correct path
    expected_path = f"testing/{microservice}/context/TC-ANALYSIS-{run_id}.md"
    assert result_path == expected_path
    assert os.path.exists(result_path)

    # Content is valid OKF with required frontmatter
    with open(result_path) as f:
        content = f.read()

    assert "---" in content  # YAML frontmatter
    assert "type: TC-ANALYSIS" in content
    assert "status: draft" in content
    assert f"run_id: {run_id}" in content
    assert f"microservice: {microservice}" in content
    assert "skill: postman-context-impact-analyzer" in content
