---
type: PTA
title: "Plan de Test Data de Automatización - [Service Name]"
version: 0.1.0
status: draft
owner: team:quality-engineering
created_at: 2026-12-11
x-okf-version: STD-OKF-001-v0.4.0-stable
---

# Plan de Test Data de Automatización (PTA)

## Data Architecture

### Test Run ID Scheme

**UUID v4 per execution:** One unique identifier per complete test run, used to tag all fixtures and cleanup resources.

```
test_run_id: 550e8400-e29b-41d4-a716-446655440000
```

**Resource naming:** All created resources tagged with test_run_id:
```
distributor_{test_run_id}_001
user_{test_run_id}_shop
order_{test_run_id}_temp
```

### PII Policy

- **Prohibited:** Real personally identifiable information (names, emails, phone numbers, credit cards) without explicit authorization
- **Allowed:** Synthetic data (faker library), masked data, or reference data from authorized test warehouse
- **Verification:** Automated masking check in test suite ensures no hardcoded PII

### Cleanup External

Data cleanup is external to the test execution:
- Cleanup scripts are bash/Python scripts called after TC completion
- Never restore entire shared databases (risk of concurrent test corruption)
- Idempotent cleanup: safe to run twice without failure

## Dataset Catalog

### Fixtures by Test Case

| TC ID | Fixture Name | Generator | Fields | Location |
|-------|--------------|-----------|--------|----------|
| TC-001 | valid_distributor | faker | ruc, name, email | `test/functional/data/fixtures/TC-001_valid_distributor.json` |
| TC-002 | invalid_ruc | faker | ruc (invalid), name, email | `test/functional/data/fixtures/TC-002_invalid_ruc.json` |

## Cleanup Responsibility

| Resource Type | Owned By | Trigger | Timeout | Retry |
|---|---|---|---|---|
| database_record (distributors) | T03 Test Data Manager | After TC complete | 30s | 3x |
| database_record (orders) | T03 Test Data Manager | After TC complete | 30s | 3x |

**Failure Mode:** `alert_and_defer_to_external` — if cleanup fails, log error and defer to DBA query.

## Data Isolation Strategy

### Sequential Execution (Same TC, Different Runs)

1. Run 1: test_run_id = UUID-1 → creates distributor_UUID-1_001
2. Cleanup: `cleanup_distributor.sh --run-id UUID-1` → deletes only records with test_run_id = UUID-1
3. Run 2: test_run_id = UUID-2 → creates distributor_UUID-2_001 (independent)

**Verification:** Two consecutive runs of same TC produce independent datasets (no data contamination).

### Concurrent Execution (Multiple TCs, Same Run)

Each TC within same run uses same test_run_id but independent fixtures.

**Verification:** Concurrent TCs can run without blocking each other; cleanup defers to external until all TCs complete.

## Exceptions & Waived Items

None currently. All TCs support data isolation with synthetic/masked data and external cleanup.

---

**Gate:** G3 (Test Data Ready)  
**Evidence:** test-data-manifest.yaml, cleanup-strategy.yaml, evidence.jsonl (isolation verification)
