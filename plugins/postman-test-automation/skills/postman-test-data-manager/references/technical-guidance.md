# Technical Guidance — Test Data Manager (T03)

## Test Run ID Scheme

Every execution uses a **unique identifier (UUID v4)** to isolate data:

```
test_run_id = 550e8400-e29b-41d4-a716-446655440000
```

Resource naming:
```
distributor_{test_run_id}_001
user_{test_run_id}_shop
order_{test_run_id}_temp
```

**Rules:**
- One UUID per run (not per TC)
- All fixtures/resources tagged with this ID
- Cleanup script uses `--run-id {uuid}` to delete only tagged resources
- Never modifies global/shared data

## Data Isolation Strategy

**Before each TC:**
1. Generate new test_run_id (UUID)
2. Create fixtures with this ID
3. Execute TC with isolated data
4. After TC: cleanup script removes only this run's resources

**Verification:**
```python
run1_id = "uuid-1"
run2_id = "uuid-2"

tc.setup(run1_id)  # Creates distributor_uuid-1_001
tc.execute()
tc.teardown()      # Cleanup script: DELETE WHERE run_id = 'uuid-1'

tc.setup(run2_id)  # Creates distributor_uuid-2_001 (independent!)
tc.execute()
tc.teardown()
```

Result: Two runs of same TC create independent data, no contamination.

## Cleanup Strategy: Idempotence

**Idempotent cleanup** = running twice never fails:

```bash
# First run: finds and deletes resources
cleanup_distributor.sh --run-id uuid-1
# Returns 0 (success)

# Second run: no resources found
cleanup_distributor.sh --run-id uuid-1
# Also returns 0 (success, not "nothing to delete"
error)
```

**Implementation:**
```bash
#!/bin/bash
RUN_ID=$1
set -e

# Find resources (may be empty)
RECORDS=$(sqlite3 db.db "SELECT id FROM distributors WHERE run_id='$RUN_ID'")

# Delete if any (safe if empty)
if [ ! -z "$RECORDS" ]; then
  sqlite3 db.db "DELETE FROM distributors WHERE run_id='$RUN_ID'"
fi

exit 0  # Always succeed
```

## PII Masking

**Prohibited:** Real PII (names, emails, phone, credit cards) without authorization

**Allowed:**
- Synthetic data: faker library generates fake-but-realistic data
- Masked data: real structure, synthetic values
- Reference: external data warehouse authorized for testing

**Example:**
```python
# BAD: Real data
{
  "email": "alice@company.com",
  "phone": "+1-555-1234"
}

# GOOD: Synthetic
{
  "email": "alice.fake.0092@test.local",  # faker.email()
  "phone": "+1-555-9876"  # faker.phone_number()
}

# GOOD: Reference
{
  "email": "test.distributor.001@testdata.internal",
  "phone": "+1-555-TEST-0001"
}
```

## Cleanup Failure Recovery

If cleanup fails during run:

1. **Alert:** Log error with run_id
2. **Defer:** Mark run as "cleanup_failed" in evidence.jsonl
3. **Retry:** Manual retry with same run_id (idempotent cleanup ensures safety)
4. **External:** DBA can clean with query: `DELETE FROM * WHERE run_id='{uuid}'`

**Never:** Auto-restore global DB (too risky with concurrent runs)

## Minimal T03 Example

**Input:** TC-001 "Register Distributor"

**PTA output:**
```yaml
test_data_architecture:
  scheme: uuid-v4-per-run
  pii_policy: synthetic_or_masked
  cleanup_external: true
  fixtures:
    - tc_id: TC-001
      name: valid_distributor
      generator: faker
      fields:
        - ruc: "20123456789"  # Synthetic RUC
        - name: "Acme Corp"   # Faker company
        - email: "test@testdata.local"
```

**test-data-manifest.yaml output:**
```yaml
run_id: RUN-20261211-001
fixtures:
  - tc_id: TC-001
    test_run_id: "550e8400-e29b-41d4"
    name: "valid_distributor"
    path: "codebase/customer-service/test/functional/data/fixtures/distributor.json"
    cleanup:
      script: "codebase/customer-service/test/functional/scripts/cleanup_distributor.sh"
      args: "--run-id 550e8400-e29b-41d4"
```

**cleanup-strategy.yaml output:**
```yaml
strategies:
  - tc_id: TC-001
    cleanup_script: "codebase/customer-service/test/functional/scripts/cleanup_distributor.sh"
    timeout_seconds: 30
    max_retries: 3
    idempotent: true
    failure_mode: "defer_to_external"
```

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 6 (T03: test-data isolation, cleanup, PII policy)
