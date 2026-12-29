# Test Data Manager Contract (T03)

## Gate: G3 — Test Data Ready

**Task:** postman-test-data-manager

**Activation:** T01 (Context Analyzer) generates automation-context.yaml and test-impact-matrix.yaml, G1 approved.

## Inputs

**Object signature (YAML):**
```yaml
tc_list:
  - id: TC-001
    title: "Register distributor (success)"
    fdt_ref: FDT-001
    preconditions:
      - "Database in clean state"
    test_run_id_scheme: "uuid-v4-per-execution"

tdr:  # Test Data Requirements (from QTD if available)
  - tc_id: TC-001
    datasets:
      - name: valid_distributor
        type: synthetic
        fields: {ruc, name, email}
    
environment_restrictions:
  pii_allowed: false
  shared_db_restore: false
  external_cleanup: true
```

## Precondition

- TC list is approved (all tc_id reference valid FDT)
- Environment constraints are known (shared vs isolated, PII policy, cleanup capability)
- Test Data Requirements document (TDR) exists or can be derived from TC

## Procedure

1. **Validate Inputs:**
   - Check all TC have fdt_ref and are approved
   - Verify environment supports data isolation (test_run_id scheme possible)
   - Confirm PII masking capability if sensitive data involved

2. **Design Datasets:**
   - For each TC precondition, create fixture or factory
   - Use test_run_id (UUID per run) for resource identification
   - Ensure data is synthetic or masked (no real PII)

3. **Define Cleanup Strategy:**
   - External cleanup script per TC (not in-process)
   - Idempotent: running twice = success, not error
   - Timeout and retry policy
   - Track owned resources by test_run_id

4. **Verify Isolation:**
   - Two sequential runs of same TC → independent datasets
   - No residual state from previous run
   - No global DB modifications (restore entire DB on failure)

5. **Document:**
   - PTA (Plan de Test Data de Automatización) OKF-001 document
   - test-data-manifest.yaml (inventory of fixtures/factories)
   - cleanup-strategy.yaml (recovery procedures)

6. **Emit Outputs & Propose G3**

## Outputs

**PTA Document** (OKF-001 format):
- Type: PTA
- Frontmatter: title, version, status, owner, generated.by, generated.at
- Sections:
  - **Data Architecture:** test_run_id scheme, PII policy, ownership rules
  - **Dataset Catalog:** per TC, preconditions, fixture type (synthetic/masked/external)
  - **Cleanup Responsibility:** who owns cleanup (task vs external), timeout, failure mode
  - **Isolation Strategy:** how tests avoid contamination
  - **Exceptions & Waived Items:** any cases where data isolation not possible

**test-data-manifest.yaml:**
```yaml
run_id: RUN-20261211-001
test_data:
  - tc_id: TC-001
    test_run_id: "12345-uuid"
    preconditions:
      - type: fixture
        name: valid_distributor_fixture
        location: "codebase/<service>/test/functional/data/fixtures/distributor_valid.json"
    cleanup:
      script: "codebase/<service>/test/functional/scripts/cleanup_distributor.sh"
      trigger: "after_tc_complete"
      timeout_seconds: 30
      idempotent: true
```

**cleanup-strategy.yaml:**
```yaml
run_id: RUN-20261211-001
cleanup_plan:
  - tc_id: TC-001
    owned_resources:
      - type: database_record
        identifier: "test_run_id = {12345-uuid}"
    cleanup_script: "codebase/<service>/test/functional/scripts/cleanup_distributor.sh"
    cleanup_command: "cleanup_distributor.sh --run-id {test_run_id}"
    max_retries: 3
    timeout_seconds: 30
    failure_mode: "alert_and_defer_to_external"
```

## Postcondition

- PTA exists as valid OKF-001 document
- test-data-manifest.yaml lists all TC datasets and cleanup triggers
- cleanup-strategy.yaml specifies external cleanup procedures
- All TC can be executed independently (no cross-TC data dependency)
- Two sequential TC-001 runs produce independent data (verified by test)

## Readiness

**Result: READY** if:
- PTA passes OKF-001 validation
- Cleanup strategy is idempotent and timeout is specified
- No PII hardcoded (all masked or synthetic)
- test-data-manifest covers all TC in context

**Result: NOT_READY** if:
- Real PII detected without authorization
- Cleanup script missing or non-idempotent
- Shared database restore required but not available

## Evidence

Stored in `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T03/`:
- PTA (OKF-001 document)
- test-data-manifest.yaml
- cleanup-strategy.yaml
- evidence.jsonl (test run logs, isolation verification)

**Gate proposal evidence_ref:** ["PTA", "test-data-manifest.yaml", "cleanup-strategy.yaml"]

## Bloqueo

Gates **block T04** if:
- PTA is invalid (frontmatter incomplete, type not PTA)
- Cleanup strategy is missing timeout or is non-idempotent
- Real data (PII) detected without documented authorization
- T03 decision.result ≠ APPROVED

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 6 (T03), section 7 (DAG), section 10 (pathmap)
