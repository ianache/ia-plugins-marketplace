# Test Case Automator Contract (T04)

## Gate: G4 — Automation Implementation Ready

**Task:** postman-test-case-automator

**Activation:** T02 (Collection Designer) generates collection-design.yaml and T03 (Test Data Manager) generates TDA with G3 approved.

## Inputs

**Object signature (YAML):**
```yaml
tc_list:
  - id: TC-001
    title: "Register distributor (success)"
    acceptance_criteria:
      - "Given valid distributor data"
      - "When POST /distributors"
      - "Then status 200 and ID returned"
    
collection_design:
  structure:
    - folder: "Distributors"
      requests:
        - Setup
        - Execute
        - Verify
        - Teardown

test_data_manifest:
  fixtures:
    - tc_id: TC-001
      name: valid_distributor
      location: "fixtures/TC-001_valid_distributor.json"
```

## Precondition

- TC list is approved from T01
- Collection design structure matches TC count
- Test data manifest (from T03) provides fixture paths
- OpenAPI or service specification available for endpoint validation

## Procedure

1. **For each TC:** Parse acceptance criteria (Given-When-Then format)
2. **Implement SEVT phases:** Setup (Pre-request), Execute (request), Verify (Tests script with Assertions), Teardown
3. **Create request in Collection:**
   - Request name: `[TC-ID] [PHASE] [Description]`
   - URL: Resolved from OpenAPI or service spec
   - Pre-request script: Load fixture, set variables
   - Tests script: Chai assertions matching oracle
4. **Translate oracle to Assertion:**
   - AC: "status 200" → `pm.test("Status code 200", () => pm.response.code === 200)`
   - AC: "ID returned" → `pm.test("Response has id", () => pm.response.json().id !== undefined)`
5. **Maintain traceability:** `tc-request-mapping.yaml` links TC-ID → request names
6. **Emit outputs & propose G4**

## Outputs

**postman.json (Collection v2.1):**
- Request per TC per phase (SEVT)
- Pre-request scripts load fixtures from pathmap
- Tests scripts contain oracle-preserving Assertions
- Variables for baseUrl, auth tokens, test_run_id

**tc-request-mapping.yaml:**
```yaml
run_id: RUN-20261211-001
traceability:
  - tc_id: TC-001
    oracle_source: "TC-001 from QAS"
    requests:
      - request_id: "TC-001-Setup"
        name: "TC-001 Setup register distributor"
        phase: Setup
        url: "POST /distributors/setup"
      - request_id: "TC-001-Execute"
        name: "TC-001 Execute register distributor"
        phase: Execute
        url: "POST /distributors"
        assertions:
          - "Status code 200"
          - "Response contains id"
      - request_id: "TC-001-Verify"
        name: "TC-001 Verify distributor registered"
        phase: Verify
        url: "GET /distributors/{id}"
      - request_id: "TC-001-Teardown"
        name: "TC-001 Teardown cleanup"
        phase: Teardown
        url: "POST /distributors/{id}/cleanup"
```

## Postcondition

- postman.json is valid Collection v2.1 (passable to Newman)
- Every TC has SEVT requests in Collection
- Every oracle from TC AC is preserved as Assertion in Tests script
- tc-request-mapping.yaml documents TC→request traceability
- No hardcoded credentials or test_run_id values (use variables)

## Readiness

**Result: READY** if:
- postman.json validates (JSON schema)
- All TC have traceability
- Assertions cover all AC
- No real credentials in Collection

**Result: NOT_READY** if:
- Missing request phases (incomplete SEVT)
- Oracle mismatch (AC says X, Assertion checks Y)
- Real credentials detected

## Evidence

Stored in `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T04/`:
- postman.json (Collection)
- tc-request-mapping.yaml (traceability)
- evidence.jsonl (oracle validation, schema checks)

**Gate proposal evidence_ref:** ["postman.json", "tc-request-mapping.yaml"]

## Bloqueo

Gates **block T05** if:
- postman.json invalid
- TC→request mapping incomplete
- Oracles ambiguous or not preserved

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 6 (T04), section 8 (Collection structure)
