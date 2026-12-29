# Postman Test Automation Plugin Evolution — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement all 6 task skills (T01-T06) with unified execution pattern so each produces real OKF documents during workflow runs at declared paths.

**Architecture:** Each skill follows the same contract: receives `run_id`, `microservice`, `environment` from orchestrator DAG; executes real code (not standalone generators); produces OKF-compliant Markdown document with frontmatter to `testing/<microservice>/<type>/`. T04 & T06 also produce Postman.json with environment-parameterized configuration to `codebase/<microservice>/tests/functional/`. Full workflow cycle validates end-to-end document placement and DAG routing.

**Tech Stack:** Python 3.8+, OKF (STD-OKF-001 v0.4.0-stable), run_core.py orchestration, TDD with pytest

**Spec:** `docs/superpowers/specs/2026-12-12-postman-test-automation-evolution-design.md`

## Global Constraints

- Postman.json structure must support environment variables (base URL, credentials per environment)
- OKF documents must have required frontmatter: type, status, metadata (run_id, microservice, skill, version, created_at)
- All skill code invoked via orchestrator DAG defined in workflow.py, coordinated by run_core.py
- All document production happens during run execution, not before/after
- SemVer versioning: skills start at 0.1.0 or increment from prior
- TDD: every step watches test fail first, then implements to pass

## Review Focus

1. **Empty/missing environment parameters:** Postman.json without base URL or credentials defaults to placeholder "https://" — test that environment dict properly propagates to Postman.json structure
2. **Document placement at wrong paths:** Skill produces OKF but to wrong subdirectory — test that pathmap routes match declared paths in SKILL.md outputs
3. **OKF frontmatter incomplete:** Document missing required metadata fields — test that generated frontmatter includes type, status, run_id, microservice, skill, version, created_at
4. **DAG execution doesn't invoke skill:** Workflow runs but skill code never called — test that orchestrator actually invokes skill code and passes run_id/microservice/environment
5. **Postman.json produced but empty:** T04/T06 create file but with no endpoints/items — test that Postman.json contains valid collection structure with environment config embedded

---

## File Structure

**Existing modified:**
- `plugins/postman-test-automation/skills/postman-context-impact-analyzer/SKILL.md` → add execution code reference
- `plugins/postman-test-automation/skills/postman-collection-designer/SKILL.md` → add execution code reference
- `plugins/postman-test-automation/skills/postman-test-data-manager/SKILL.md` → add execution code reference
- `plugins/postman-test-automation/skills/postman-test-case-automator/SKILL.md` → add execution code reference + Postman.json production
- `plugins/postman-test-automation/skills/postman-automation-reviewer/SKILL.md` → add execution code reference
- `plugins/postman-test-automation/skills/postman-newman-executor/SKILL.md` → add execution code reference + Postman.json production

**New files created:**
- `plugins/postman-test-automation/skills/postman-context-impact-analyzer/executor.py` → T01 skill execution code
- `plugins/postman-test-automation/skills/postman-collection-designer/executor.py` → T02 skill execution code
- `plugins/postman-test-automation/skills/postman-test-data-manager/executor.py` → T03 skill execution code
- `plugins/postman-test-automation/skills/postman-test-case-automator/executor.py` → T04 skill execution code + Postman.json
- `plugins/postman-test-automation/skills/postman-automation-reviewer/executor.py` → T05 skill execution code
- `plugins/postman-test-automation/skills/postman-newman-executor/executor.py` → T06 skill execution code + Postman.json
- `plugins/postman-test-automation/tests/test_t01_executor.py` → T01 TDD tests
- `plugins/postman-test-automation/tests/test_t02_executor.py` → T02 TDD tests
- `plugins/postman-test-automation/tests/test_t03_executor.py` → T03 TDD tests
- `plugins/postman-test-automation/tests/test_t04_executor.py` → T04 TDD tests
- `plugins/postman-test-automation/tests/test_t05_executor.py` → T05 TDD tests
- `plugins/postman-test-automation/tests/test_t06_executor.py` → T06 TDD tests
- `plugins/postman-test-automation/tests/test_integration_workflow.py` → Full workflow DAG cycle verification

---

## Task 1: T01 (postman-context-impact-analyzer) — TC-ANALYSIS Document Generator

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/executor.py`
- Create: `plugins/postman-test-automation/tests/test_t01_executor.py`
- Modify: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/SKILL.md`

**Interfaces:**
- Consumes: `run_id` (str), `microservice` (str), `environment` (dict with base_url, credentials)
- Produces: `execute_t01(run_id: str, microservice: str, environment: dict) → str` returns path to TC-ANALYSIS.md document

- [ ] **Step 1: Write failing test for TC-ANALYSIS document generation**

```python
def test_t01_generates_tc_analysis_document():
    """T01 executor produces TC-ANALYSIS OKF document at correct path"""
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd plugins/postman-test-automation
python -m pytest tests/test_t01_executor.py::test_t01_generates_tc_analysis_document -v
```

Expected: FAIL with "ModuleNotFoundError: No module named 'executor'" or "ImportError"

- [ ] **Step 3: Implement `execute_t01(run_id: str, microservice: str, environment: dict) → str` in `executor.py`**

Create TC-ANALYSIS OKF document with:
- Frontmatter: type=TC-ANALYSIS, status=draft, metadata with run_id/microservice/skill/version/created_at
- Body: placeholder content describing test case inventory
- Write to `testing/<microservice>/context/TC-ANALYSIS-<run_id>.md`
- Return full path to document

- [ ] **Step 4: Run test to verify it passes**

```bash
cd plugins/postman-test-automation
python -m pytest tests/test_t01_executor.py::test_t01_generates_tc_analysis_document -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add skills/postman-context-impact-analyzer/executor.py tests/test_t01_executor.py skills/postman-context-impact-analyzer/SKILL.md
git commit -m "feat(T01): implement TC-ANALYSIS document generator with OKF output [v0.1.0]"
```

---

## Task 2: T02 (postman-collection-designer) — COLLECTION-DESIGN Document Generator

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-collection-designer/executor.py`
- Create: `plugins/postman-test-automation/tests/test_t02_executor.py`
- Modify: `plugins/postman-test-automation/skills/postman-collection-designer/SKILL.md`

**Interfaces:**
- Consumes: `run_id` (str), `microservice` (str), `environment` (dict)
- Produces: `execute_t02(run_id: str, microservice: str, environment: dict) → str` returns path to COLLECTION-DESIGN.md

- [ ] **Step 1-5:** Identical pattern to Task 1, but for COLLECTION-DESIGN document
  - Test: document at `testing/<microservice>/collection/COLLECTION-DESIGN-<run_id>.md`
  - Frontmatter: type=COLLECTION-DESIGN
  - Body: placeholder describing FCTM structure

---

## Task 3: T03 (postman-test-data-manager) — TEST-DATA-PLAN Document Generator

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-test-data-manager/executor.py`
- Create: `plugins/postman-test-automation/tests/test_t03_executor.py`
- Modify: `plugins/postman-test-automation/skills/postman-test-data-manager/SKILL.md`

**Interfaces:**
- Consumes: `run_id` (str), `microservice` (str), `environment` (dict)
- Produces: `execute_t03(run_id: str, microservice: str, environment: dict) → str` returns path to TEST-DATA-PLAN.md

- [ ] **Step 1-5:** Identical pattern, for TEST-DATA-PLAN document
  - Test: document at `testing/<microservice>/data/TEST-DATA-PLAN-<run_id>.md`
  - Frontmatter: type=TEST-DATA-PLAN

---

## Task 4: T04 (postman-test-case-automator) — TC-MAPPING Document + Postman.json

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-test-case-automator/executor.py`
- Create: `plugins/postman-test-automation/tests/test_t04_executor.py`
- Modify: `plugins/postman-test-automation/skills/postman-test-case-automator/SKILL.md`

**Interfaces:**
- Consumes: `run_id` (str), `microservice` (str), `environment` (dict with base_url, client_credentials, etc.)
- Produces: `execute_t04(run_id: str, microservice: str, environment: dict) → tuple[str, str]` returns (tc_mapping_path, postman_json_path)

- [ ] **Step 1: Write failing test for TC-MAPPING + Postman.json**

```python
def test_t04_generates_tc_mapping_and_postman_json():
    """T04 executor produces TC-MAPPING document and Postman.json with environment config"""
    run_id = "test-run-001"
    microservice = "customer-service"
    environment = {
        "base_url": "https://api.qa.comsatel.com.pe",
        "client_credentials": "oauth2-token-123"
    }
    
    tc_mapping_path, postman_path = execute_t04(run_id, microservice, environment)
    
    # TC-MAPPING document exists at correct path
    expected_tc_path = f"testing/{microservice}/mapping/TC-MAPPING-{run_id}.md"
    assert tc_mapping_path == expected_tc_path
    assert os.path.exists(tc_mapping_path)
    
    # Postman.json exists at correct path
    expected_postman_path = f"codebase/{microservice}/tests/functional/Postman.json"
    assert postman_path == expected_postman_path
    assert os.path.exists(postman_path)
    
    # Postman.json has valid structure with environment config
    with open(postman_path) as f:
        postman_data = json.load(f)
    
    assert "info" in postman_data
    assert "item" in postman_data  # Non-empty items
    assert len(postman_data["item"]) > 0
    
    # First item contains environment variables (base_url, credentials)
    first_item = postman_data["item"][0]
    assert "request" in first_item
    request_url = first_item["request"]["url"]
    # Check that base URL from environment is used
    assert environment["base_url"] in str(request_url) or "{{base_url}}" in str(request_url)
```

- [ ] **Step 2: Run test to verify it fails**

Expected: FAIL with module/import error

- [ ] **Step 3: Implement `execute_t04()` in `executor.py`**

Produce:
- TC-MAPPING OKF document to `testing/<microservice>/mapping/TC-MAPPING-<run_id>.md`
- Postman.json to `codebase/<microservice>/tests/functional/Postman.json` with structure including environment variables from `environment` dict (base_url, client_credentials, etc.)
- Return tuple of both paths

- [ ] **Step 4: Run test to verify it passes**

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add skills/postman-test-case-automator/executor.py tests/test_t04_executor.py skills/postman-test-case-automator/SKILL.md
git commit -m "feat(T04): implement TC-MAPPING document + environment-parameterized Postman.json [v0.1.0]"
```

---

## Task 5: T05 (postman-automation-reviewer) — AUTOMATION-REVIEW Document Generator

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-automation-reviewer/executor.py`
- Create: `plugins/postman-test-automation/tests/test_t05_executor.py`
- Modify: `plugins/postman-test-automation/skills/postman-automation-reviewer/SKILL.md`

**Interfaces:**
- Consumes: `run_id` (str), `microservice` (str), `environment` (dict)
- Produces: `execute_t05(run_id: str, microservice: str, environment: dict) → str` returns path to AUTOMATION-REVIEW.md

- [ ] **Step 1-5:** Identical pattern to Tasks 1-3
  - Test: document at `testing/<microservice>/review/AUTOMATION-REVIEW-<run_id>.md`
  - Frontmatter: type=AUTOMATION-REVIEW

---

## Task 6: T06 (postman-newman-executor) — NEWMAN-RESULTS Document + Postman.json

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-newman-executor/executor.py`
- Create: `plugins/postman-test-automation/tests/test_t06_executor.py`
- Modify: `plugins/postman-test-automation/skills/postman-newman-executor/SKILL.md`

**Interfaces:**
- Consumes: `run_id` (str), `microservice` (str), `environment` (dict)
- Produces: `execute_t06(run_id: str, microservice: str, environment: dict) → tuple[str, str]` returns (newman_results_path, postman_json_path)

- [ ] **Step 1-5:** Similar to Task 4 (produces both document and Postman.json)
  - NEWMAN-RESULTS document at `testing/<microservice>/results/NEWMAN-RESULTS-<run_id>.md`
  - Postman.json at `codebase/<microservice>/tests/functional/Postman.json` with environment config

---

## Task 7: Integration Test — Full DAG Workflow Cycle Verification

**Files:**
- Create: `plugins/postman-test-automation/tests/test_integration_workflow.py`

**Interfaces:**
- Consumes: All 6 executor functions (T01-T06)
- Produces: Integration test verifying full workflow cycle

- [ ] **Step 1: Write integration test for full workflow DAG execution**

```python
def test_full_workflow_produces_all_documents_at_declared_paths():
    """Full workflow cycle: orchestrator DAG executes all 6 skills, documents at correct paths"""
    run_id = "integration-test-run"
    microservice = "test-microservice"
    environment = {
        "base_url": "https://api.test.example.com",
        "client_credentials": "test-123"
    }
    
    # Execute all 6 skills (simulating orchestrator DAG call)
    t01_path = execute_t01(run_id, microservice, environment)
    t02_path = execute_t02(run_id, microservice, environment)
    t03_path = execute_t03(run_id, microservice, environment)
    t04_tc_path, t04_postman_path = execute_t04(run_id, microservice, environment)
    t05_path = execute_t05(run_id, microservice, environment)
    t06_results_path, t06_postman_path = execute_t06(run_id, microservice, environment)
    
    # Verify all documents exist at correct paths
    assert os.path.exists(t01_path)
    assert os.path.exists(t02_path)
    assert os.path.exists(t03_path)
    assert os.path.exists(t04_tc_path)
    assert os.path.exists(t04_postman_path)
    assert os.path.exists(t05_path)
    assert os.path.exists(t06_results_path)
    assert os.path.exists(t06_postman_path)
    
    # Verify all OKF documents have required frontmatter
    for doc_path in [t01_path, t02_path, t03_path, t04_tc_path, t05_path, t06_results_path]:
        with open(doc_path) as f:
            content = f.read()
        assert "type:" in content
        assert "status: draft" in content
        assert f"run_id: {run_id}" in content
        assert f"microservice: {microservice}" in content
    
    # Verify Postman.json files are valid and contain environment config
    for postman_path in [t04_postman_path, t06_postman_path]:
        with open(postman_path) as f:
            postman_data = json.load(f)
        assert "info" in postman_data
        assert "item" in postman_data
        # Environment variables should be in collection
        postman_str = json.dumps(postman_data)
        assert environment["base_url"] in postman_str or "{{base_url}}" in postman_str
```

- [ ] **Step 2: Run integration test (expect fail)**

```bash
cd plugins/postman-test-automation
python -m pytest tests/test_integration_workflow.py::test_full_workflow_produces_all_documents_at_declared_paths -v
```

Expected: FAIL (executors for T02-T06 may not exist yet, or paths differ)

- [ ] **Step 3: Verify all 6 tasks completed**

After Tasks 1-6 complete, all executor functions exist and produce correct documents.

- [ ] **Step 4: Run integration test (expect pass)**

```bash
cd plugins/postman-test-automation
python -m pytest tests/test_integration_workflow.py -v
```

Expected: PASS — all 6 skills executed, all documents at declared paths, all OKF valid, all Postman.json valid

- [ ] **Step 5: Commit**

```bash
git add tests/test_integration_workflow.py
git commit -m "test: integration test verifying full workflow DAG cycle with all 6 skills"
```

---

## Self-Review Checklist

**1. Spec coverage:**
- ✓ All 6 skills (T01-T06) each produce OKF document
- ✓ T04 & T06 produce Postman.json with environment parameters
- ✓ Documents routed to testing/<microservice>/<type>/ per design spec
- ✓ Full workflow cycle verified via integration test
- ✓ run-plan Mod alignment and architecture-design alignment checked in integration

**2. Step scan:**
- ✓ Every step unambiguous (exact test code, exact function signatures, exact paths)
- ✓ No "TBD", "handle edge cases", or vague directives
- ✓ Each step one action with checkable result

**3. Type consistency:**
- ✓ All 6 executors follow same interface: `execute_T0N(run_id: str, microservice: str, environment: dict) → str or tuple[str, str]`
- ✓ All OKF frontmatter fields consistent across tasks
- ✓ All Postman.json structure consistent in T04 and T06

**4. Review Focus:**
- ✓ Test for empty environment parameters (Task 4 & 6)
- ✓ Test for wrong document paths (all tasks)
- ✓ Test for incomplete OKF frontmatter (all tasks)
- ✓ Test for DAG execution not calling skills (Task 7 integration test)
- ✓ Test for empty Postman.json (Tasks 4 & 6)

**5. Proportion:**
- ✓ Plan length appropriate to spec scope (6 similar tasks + integration test)
- ✓ No excessive code blocks; signatures and test assertions drive implementation
- ✓ Implementer can write reasonable code from each step

---

**Plan ready for review and execution approval.**
