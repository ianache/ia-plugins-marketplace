import os
import sys
import pytest

# Add skills to path (handle both underscores and dashes)
skills_path = os.path.join(os.path.dirname(__file__), '..', 'skills')
sys.path.insert(0, skills_path)
# Map dashes to underscores for Python imports
import importlib.util
def _import_skill(skill_name):
    """Import a skill module, handling dash-to-underscore conversion."""
    module_name = skill_name.replace('-', '_')
    spec = importlib.util.spec_from_file_location(
        module_name,
        os.path.join(skills_path, skill_name, 'executor.py')
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_t01_generates_tc_analysis_document():
    """T01 executor produces TC-ANALYSIS OKF document at correct path"""
    skill_module = _import_skill('postman-context-impact-analyzer')
    execute_tc_analysis = skill_module.execute_tc_analysis

    run_id = "test-run-001"
    microservice = "customer-service"
    environment = {
        "base_url": "https://api.qa.comsatel.com.pe",
        "client_credentials": "test-creds"
    }

    # Create temp directory for test
    import tempfile
    import shutil
    temp_dir = tempfile.mkdtemp()
    try:
        result_path = execute_tc_analysis(run_id, microservice, environment, workspace=temp_dir)

        # Document exists at correct path (normalize for cross-platform comparison)
        expected_path = os.path.normpath(os.path.join(temp_dir, f"testing/{microservice}/context/TC-ANALYSIS-{run_id}.md"))
        assert os.path.normpath(result_path) == expected_path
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
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
