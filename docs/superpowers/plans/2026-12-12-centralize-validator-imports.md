# Centralize Validator Imports Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor 44 plugin files to import validators from centralized `iap_kbm_core` library instead of local copies, eliminating code duplication and ensuring a single source of truth.

**Architecture:** `iap_kbm_core` has been created as the central package with:
- `iap_kbm_core.validators.okf` module (copied from architecture-design)
- `iap_kbm_core.okf_promote` module (centralized from okf_promote_block.py)
- Both modules export their public functions via `__init__.py`

Tasks systematically refactor imports in three groups: validators in architecture-design (7 files), validators in business-knowledge (8 files), validators in other plugins (24 files), and okf_promote imports in test/core files (5 files).

**Tech Stack:** Python 3.8+, pytest for validation, existing OKF-001 standard compliance

**Spec:** iap_kbm_core library with centralized validator code

## Global Constraints

- All imports must resolve to `iap_kbm_core.validators` or `iap_kbm_core.okf_promote`
- Tests must pass after each refactor group
- No behavioral changes to validators or promote functions
- Maintain compatibility with existing orchestrator workflows

## Review Focus

1. **Relative imports breaking across package boundaries** - Files in nested skills/ directories may fail to import from parent directory. Each file tested in isolation.
2. **Missing okf_promote exports** - Public functions not properly exposed in __init__.py would silently break orchestrator code. Must verify all used functions are exported.
3. **Test isolation with iap_kbm_core dependency** - Tests that mock or patch validators need to reference the correct module path. Incorrect mocks silently pass.
4. **Circular dependency or import errors** - iap_kbm_core importing from plugins would create cycles. Must verify no such paths exist.
5. **Copy-paste errors during bulk refactor** - 44 files with similar but slightly different imports require careful handling of variations (e.g., `from validate_okf import main` vs `from validate_okf import validate`).

---

## Task 1: Verify iap_kbm_core exports and test imports

**Files:**
- Verify: `plugins/scripts/iap_kbm_core/iap_kbm_core/__init__.py`
- Verify: `plugins/scripts/iap_kbm_core/iap_kbm_core/validators/__init__.py`
- Create/Verify: `plugins/scripts/iap_kbm_core/iap_kbm_core/okf_promote/__init__.py` (if it doesn't exist as a module)
- Test: `plugins/scripts/test_import_iap_kbm_core.py` (new test file)

**Interfaces:**
- Consumes: Existing iap_kbm_core structure
- Produces: Verified exports for all functions that will be imported: `validate_okf_file` from validators, and `okf_promote, okf_drift, okf_meta, okf_set_status, okf_check_promotable, okf_sha, _okf_rel` from okf_promote

- [ ] **Step 1: Check if `iap_kbm_core/okf_promote/__init__.py` exists as a package**

Run: `ls -la plugins/scripts/iap_kbm_core/iap_kbm_core/okf_promote/`
Expected: Either a directory with __init__.py or just okf_promote.py file

- [ ] **Step 2: If okf_promote is a file (not a package), create okf_promote/__init__.py to wrap it**

If the directory doesn't exist, create `plugins/scripts/iap_kbm_core/iap_kbm_core/okf_promote/__init__.py` that imports all public functions from the okf_promote module. Check the file at `plugins/scripts/iap_kbm_core/iap_kbm_core/okf_promote.py` to see if it's a file or directory first.

- [ ] **Step 3: Write test to verify all required imports work**

Create `plugins/scripts/test_import_iap_kbm_core.py`:

```python
def test_import_validate_okf_file():
    """Verify validate_okf_file is accessible from iap_kbm_core.validators"""
    from iap_kbm_core.validators import validate_okf_file
    assert callable(validate_okf_file)

def test_import_okf_promote_functions():
    """Verify okf_promote functions are accessible"""
    from iap_kbm_core.okf_promote import (
        okf_promote, okf_drift, okf_meta, okf_set_status,
        okf_check_promotable, okf_sha, _okf_rel
    )
    assert all(callable(f) for f in [
        okf_promote, okf_drift, okf_meta, okf_set_status,
        okf_check_promotable, okf_sha, _okf_rel
    ])

def test_iap_kbm_core_package_structure():
    """Verify iap_kbm_core is importable"""
    import iap_kbm_core
    assert hasattr(iap_kbm_core, 'validators')
    assert hasattr(iap_kbm_core, 'okf_promote')
```

- [ ] **Step 4: Run test to verify all imports work**

Run: `cd plugins/scripts && python -m pytest test_import_iap_kbm_core.py -v`
Expected: All 3 tests pass

- [ ] **Step 5: Commit**

```bash
git add plugins/scripts/test_import_iap_kbm_core.py
git add plugins/scripts/iap_kbm_core/iap_kbm_core/okf_promote/__init__.py  # if created
git commit -m "test: add import verification for iap_kbm_core centralized validators"
```

---

## Task 2: Refactor validate_okf imports in architecture-design plugin (7 skills)

**Files:**
- Modify: `plugins/architecture-design/skills/*/scripts/validate.py` (7 files total)
  - architecture-asr-and-solution-designer
  - architecture-conformance-assessor
  - architecture-context-and-evidence-designer
  - architecture-decision-governor
  - architecture-development-handoff
  - architecture-evolution-governor
  - Plus: `plugins/architecture-design/tests/test_structure.py`

**Interfaces:**
- Consumes: Existing `from validate_okf import main` or `from validate_okf import validate` statements
- Produces: Updated imports using `from iap_kbm_core.validators import validate_okf_file`

- [ ] **Step 1: Check current imports in architecture-design validate.py files**

Run: `grep -r "from validate_okf import" plugins/architecture-design/skills/*/scripts/validate.py | head -3`
Expected: Shows `from validate_okf import main` or similar

- [ ] **Step 2: Identify exact import patterns**

Run: `grep -r "from validate_okf import" plugins/architecture-design/ --include="*.py"`
Expected: Lists all validate_okf imports in architecture-design

- [ ] **Step 3: Write test for one skill's validate.py to verify refactoring**

Create temporary test `plugins/architecture-design/tests/test_validate_imports.py`:

```python
def test_validate_okf_import_works():
    """Test that the refactored validate.py can import and use validate_okf_file"""
    # Import should work without errors
    from iap_kbm_core.validators import validate_okf_file
    # Function should be callable
    assert callable(validate_okf_file)
```

- [ ] **Step 4: Run test before refactoring**

Run: `cd plugins/architecture-design && python -m pytest tests/test_validate_imports.py::test_validate_okf_import_works -v`
Expected: PASS (verifies iap_kbm_core is accessible from this location)

- [ ] **Step 5: Refactor all 7 validate.py files and test_structure.py**

For each file, replace `from validate_okf import main` with `from iap_kbm_core.validators import validate_okf_file` and update any usages. All 8 files need this change:
- plugins/architecture-design/skills/architecture-asr-and-solution-designer/scripts/validate.py
- plugins/architecture-design/skills/architecture-conformance-assessor/scripts/validate.py
- plugins/architecture-design/skills/architecture-context-and-evidence-designer/scripts/validate.py
- plugins/architecture-design/skills/architecture-decision-governor/scripts/validate.py
- plugins/architecture-design/skills/architecture-development-handoff/scripts/validate.py
- plugins/architecture-design/skills/architecture-evolution-governor/scripts/validate.py
- plugins/architecture-design/tests/test_structure.py

- [ ] **Step 6: Run architecture-design tests**

Run: `cd plugins/architecture-design && python -m pytest tests/ -v`
Expected: All existing tests pass

- [ ] **Step 7: Commit**

```bash
git add plugins/architecture-design/skills/*/scripts/validate.py
git add plugins/architecture-design/tests/test_structure.py
git commit -m "refactor(architecture-design): centralize validate_okf imports to iap_kbm_core"
```

---

## Task 3: Refactor validate_okf imports in business-knowledge plugin (8 skills)

**Files:**
- Modify: `plugins/business-knowledge/skills/*/scripts/validate.py` (8 files total)
  - biz-context-objectives-analyst
  - biz-glossary-curator
  - biz-information-model-designer
  - biz-knowledge-orchestrator
  - biz-pack-validator-publisher
  - biz-rules-modeler
  - biz-scenario-modeler
  - biz-stakeholder-capability-mapper

**Interfaces:**
- Consumes: Existing `from validate_okf import main` statements
- Produces: Updated imports using `from iap_kbm_core.validators import validate_okf_file`

- [ ] **Step 1: Verify import pattern in business-knowledge**

Run: `grep -r "from validate_okf import" plugins/business-knowledge/skills/*/scripts/validate.py | wc -l`
Expected: 8

- [ ] **Step 2: Run tests before refactoring to establish baseline**

Run: `cd plugins/business-knowledge && python -m pytest tests/ -v 2>&1 | head -20`
Expected: Shows test results (may have pre-existing failures, that's OK)

- [ ] **Step 3: Refactor all 8 validate.py files**

Replace `from validate_okf import main` with `from iap_kbm_core.validators import validate_okf_file` in all 8 files under plugins/business-knowledge/skills/*/scripts/validate.py

- [ ] **Step 4: Run business-knowledge tests**

Run: `cd plugins/business-knowledge && python -m pytest tests/ -v`
Expected: All tests pass (at minimum, no new failures from the import change)

- [ ] **Step 5: Commit**

```bash
git add plugins/business-knowledge/skills/*/scripts/validate.py
git commit -m "refactor(business-knowledge): centralize validate_okf imports to iap_kbm_core"
```

---

## Task 4: Refactor validate_okf imports in remaining plugins (24 files)

**Files:**
- Modify: `plugins/*/scripts/validate.py` and `plugins/*/skills/*/scripts/validate.py` in remaining plugins
  - data-modeling-database-design (8 skills)
  - ddd-domain-design (5 skills)
  - microservice-api-design (5 skills)
  - requirement-engineering (1 skill - requirements-engineering-core)
  - Other remaining plugins (see grep output for exact count)

**Interfaces:**
- Consumes: Existing `from validate_okf import main` or `from validate_okf import validate`
- Produces: Updated imports using `from iap_kbm_core.validators import validate_okf_file`

- [ ] **Step 1: List all remaining validate_okf imports outside architecture-design and business-knowledge**

Run: `grep -r "from validate_okf import" plugins/ --include="*.py" | grep -v "architecture-design" | grep -v "business-knowledge" | grep -v "iap_kbm_core"`
Expected: Lists remaining 24+ files

- [ ] **Step 2: Create a sed script to refactor all remaining files at once**

Create a temporary script that will:
- Replace `from validate_okf import main` with `from iap_kbm_core.validators import validate_okf_file`
- Replace `from validate_okf import validate` with `from iap_kbm_core.validators import validate_okf_file`
- Also update usage: if `main()` is called, change to `validate_okf_file()`

- [ ] **Step 3: Apply refactoring to remaining plugins**

For each plugin, run tests after refactoring to verify nothing broke. Focus on the highest-impact plugins first (more skills or more complex workflows).

- [ ] **Step 4: Run full plugin tests for affected plugins**

Run: `cd plugins/data-modeling-database-design && python -m pytest tests/ -v`
Run: `cd plugins/ddd-domain-design && python -m pytest tests/ -v`
Run similar for other modified plugins.
Expected: All tests pass

- [ ] **Step 5: Commit**

```bash
git add plugins/data-modeling-database-design/skills/*/scripts/validate.py
git add plugins/ddd-domain-design/skills/*/scripts/validate.py
git add plugins/microservice-api-design/skills/*/scripts/validate.py
git add plugins/requirements-engineering/skills/*/scripts/validate.py
# Add other plugins as needed
git commit -m "refactor: centralize validate_okf imports to iap_kbm_core across remaining plugins"
```

---

## Task 5: Refactor okf_promote_block imports in test and core files (5 files)

**Files:**
- Modify: `plugins/scripts/test_governance_gates.py`
- Modify: `plugins/scripts/test_rf03_orchestration_gates.py`
- Modify: `plugins/scripts/test_rf05_cicd_pipeline.py`
- Modify: `plugins/scripts/test_run_commands_behavioral.py`
- Note: Other occurrences are in okf_promote_block.py itself (copy source) - no changes needed there

**Interfaces:**
- Consumes: Existing `from okf_promote_block import ...` statements importing specific functions
- Produces: Updated imports using `from iap_kbm_core.okf_promote import ...`

- [ ] **Step 1: Identify exact imports in each test file**

Run: `grep "from okf_promote_block import" plugins/scripts/test_*.py`
Expected: Lists specific functions imported (okf_promote, okf_drift, okf_meta, etc.)

- [ ] **Step 2: Write test to verify okf_promote imports work from new location**

Create `plugins/scripts/test_okf_promote_imports.py`:

```python
def test_okf_promote_import():
    from iap_kbm_core.okf_promote import okf_promote
    assert callable(okf_promote)

def test_okf_drift_import():
    from iap_kbm_core.okf_promote import okf_drift
    assert callable(okf_drift)

def test_all_governance_functions():
    from iap_kbm_core.okf_promote import (
        okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift
    )
    assert all(callable(f) for f in [
        okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift
    ])
```

- [ ] **Step 3: Run test to verify imports work**

Run: `cd plugins/scripts && python -m pytest test_okf_promote_imports.py -v`
Expected: All tests pass

- [ ] **Step 4: Refactor imports in test_governance_gates.py**

Replace `from okf_promote_block import okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift` with `from iap_kbm_core.okf_promote import okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift`

Also handle internal imports within functions if any (e.g., the two lines with `from okf_promote_block import okf_sha, _okf_rel`)

- [ ] **Step 5: Refactor imports in remaining test files**

Apply same pattern to:
- test_rf03_orchestration_gates.py
- test_rf05_cicd_pipeline.py
- test_run_commands_behavioral.py

- [ ] **Step 6: Run affected tests to verify they still work**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py test_rf03_orchestration_gates.py test_rf05_cicd_pipeline.py test_run_commands_behavioral.py -v`
Expected: All tests pass

- [ ] **Step 7: Commit**

```bash
git add plugins/scripts/test_governance_gates.py
git add plugins/scripts/test_rf03_orchestration_gates.py
git add plugins/scripts/test_rf05_cicd_pipeline.py
git add plugins/scripts/test_run_commands_behavioral.py
git commit -m "refactor: centralize okf_promote imports to iap_kbm_core in test files"
```

---

## Task 6: Verify full test suite passes and cleanup

**Files:**
- Run: Full plugin and scripts test suites
- Verify: No local validator/promote files needed anymore

**Interfaces:**
- Consumes: Refactored codebase from Tasks 1-5
- Produces: Green full test suite with all imports centralized

- [ ] **Step 1: Run full scripts test suite**

Run: `cd plugins/scripts && python -m pytest -v 2>&1 | tail -30`
Expected: All tests pass or show only pre-existing failures

- [ ] **Step 2: Run full plugin test suites for all affected plugins**

Run: `for plugin in architecture-design business-knowledge data-modeling-database-design ddd-domain-design microservice-api-design requirements-engineering; do echo "=== Testing $plugin ==="; cd plugins/$plugin && python -m pytest tests/ -q || echo "FAILED"; done`
Expected: All pass or show only pre-existing failures

- [ ] **Step 3: Verify no remaining local imports of validate_okf or okf_promote_block exist**

Run: `grep -r "from validate_okf import\|from okf_promote_block import" plugins/ --include="*.py" | grep -v "okf_promote_block.py" | grep -v "sync_promote.py"`
Expected: Empty result (no matches outside of source/sync files)

- [ ] **Step 4: Verify iap_kbm_core is in sys.path or installed**

Run: `cd plugins && python -c "import iap_kbm_core; print('OK')"`
Expected: OK (shows module is importable)

- [ ] **Step 5: Final full integration test run**

Run: `cd plugins/scripts && python -m pytest test_*.py -v --tb=short 2>&1 | grep -E "passed|failed|ERROR"`
Expected: Shows significant number of passes, no failures related to imports

- [ ] **Step 6: Commit any remaining cleanup and add final note**

```bash
git status  # Verify no uncommitted changes from refactoring
git log --oneline | head -6  # Verify the 5 task commits are recorded
git commit --allow-empty -m "refactor: validator import centralization complete - all 44 files refactored to use iap_kbm_core"
```

---

## Implementation Checklist

- [ ] Task 1: iap_kbm_core exports verified and test imports passing
- [ ] Task 2: architecture-design validator imports refactored (8 files)
- [ ] Task 3: business-knowledge validator imports refactored (8 files)
- [ ] Task 4: Remaining plugins validator imports refactored (24 files)
- [ ] Task 5: okf_promote imports refactored in test files (5 files)
- [ ] Task 6: Full test suite verified green, no local imports remain
- [ ] Final verification: All 44 files updated, tests passing, commits recorded
