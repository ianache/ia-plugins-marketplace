# Output Path Policy — Test Data Manager (T03)

## Artifact Locations

| Artifact | Path | Responsible | Purpose |
|---|---|---|---|
| **TDA Document** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T03/TDA.md` | T03 | Test Data Architecture (OKF-001) |
| **Test Data Manifest** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T03/test-data-manifest.yaml` | T03 | Fixture inventory, cleanup triggers |
| **Cleanup Strategy** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T03/cleanup-strategy.yaml` | T03 | Recovery procedures, timeout, retry |
| **Evidence Log** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T03/evidence.jsonl` | T03 | Isolation tests, cleanup verification |
| **Fixture Data** | `codebase/<service>/test/functional/data/fixtures/*.json` | T03 | Actual test data files (synthetic/masked) |
| **Cleanup Scripts** | `codebase/<service>/test/functional/scripts/cleanup_*.sh` | T03 | Executable cleanup procedures |

## Naming Conventions

### TDA Document
- Filename: `TDA.md` (singular, standard name)
- Frontmatter type: `TDA`
- Example ID: `TDA-<service>-001`

### Test Data Manifest
- Filename: `test-data-manifest.yaml`
- Structure: `run_id` + `test_data[]` with `tc_id`, `test_run_id`, fixture metadata

### Cleanup Strategy
- Filename: `cleanup-strategy.yaml`
- Structure: `run_id` + `cleanup_plan[]` with TC cleanup procedures, timeout, retry

### Fixture Files
- Pattern: `<tc_id>_<fixture_name>.json` (lowercase, kebab-case)
- Example: `TC-001_valid_distributor.json`, `TC-002_invalid_ruc.json`
- Never: Real PII hardcoded

### Cleanup Scripts
- Pattern: `cleanup_<resource_type>.sh` (kebab-case)
- Example: `cleanup_distributor.sh`, `cleanup_order.sh`
- Idempotent: safe to run twice
- Usage: `cleanup_distributor.sh --run-id <uuid>`

## Handoff to T04

T03 produces:
1. TDA (OKF-001 document) → evidence for G3 gate
2. test-data-manifest.yaml → T04 consumes for fixture paths
3. cleanup-strategy.yaml → T06 uses for execution cleanup

**Gate G3 approval required before T04 starts.**

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 10 (pathmap), section 7 (gate G3)
