# Newman Executor Contract (T06)

## Gate: G6 — Execution & Handoff Ready

**Task:** postman-newman-executor

**Activation:** T05 (Automation Reviewer) generates automation-review-report.yaml with G5 approved.

## Inputs

**Object signature (YAML):**
```yaml
collection_path: "postman.json"
environment:
  base_url: "https://api.service.local"
  test_run_id: "550e8400-e29b-41d4-a716-446655440000"
  auth_token: "${AUTH_TOKEN_ENV}"

cleanup_strategy:
  - tc_id: TC-001
    cleanup_script: "cleanup_distributor.sh"
    timeout_seconds: 30
```

## Precondition

- postman.json is valid Collection v2.1
- Environment variables are set (AUTH_TOKEN_ENV, etc.)
- Cleanup scripts are executable and idempotent
- Newman is installed and in PATH

## Procedure

1. **Validate environment:**
   - Check Newman version: `newman --version`
   - Verify connectivity to API endpoints
   - Validate all required env vars are set

2. **Execute Newman:**
   ```bash
   newman run postman.json \
     --environment env.json \
     --reporters json,allure \
     --reporter-json-export newman-results.json \
     --reporter-allure-export allure-results
   ```

3. **Capture raw results:**
   - Exit code from Newman process
   - JSON output (passes, failures, response times)
   - Allure-formatted results

4. **Normalize results:**
   - Convert Newman JSON to STD-RUN-001 format
   - Add run_id, timestamp, summary statistics
   - Map TC-ID to request → test results

5. **Verify cleanup:**
   - For each TC in test_run_id:
     - Run cleanup script with `--run-id <uuid>`
     - Verify exit code 0
     - Log any errors to evidence.jsonl

6. **Generate reports:**
   - Allure HTML report from allure-results/
   - Metrics summary (pass rate, duration, coverage)
   - Traceability report (which TC passed/failed)

7. **Emit outputs & propose G6**

## Outputs

**newman-results.json:**
```json
{
  "run": {
    "stats": {
      "tests": {"total": 15, "pending": 0, "failed": 0},
      "assertions": {"total": 45, "pending": 0, "failed": 0},
      "requests": {"total": 15, "pending": 0, "failed": 0}
    },
    "timings": {
      "start": "2026-12-12T10:00:00Z",
      "stop": "2026-12-12T10:02:30Z"
    }
  }
}
```

**normalized-results.yaml:**
```yaml
run_id: RUN-20261211-001
test_run_id: "550e8400-e29b-41d4"
execution_timestamp: "2026-12-12T10:00:00Z"
results:
  - tc_id: TC-001
    status: PASS
    request_count: 4
    assertion_count: 3
    duration_ms: 150
  - tc_id: TC-002
    status: FAIL
    failure_reason: "Assertion failed: status code 400"
    duration_ms: 200
summary:
  total: 2
  passed: 1
  failed: 1
  pass_rate: 0.5
```

**allure-results/:** Directory with Allure-format JSON files and generated HTML report

**evidence.jsonl:** One JSON object per line
```jsonl
{"timestamp":"2026-12-12T10:00:00Z","event":"newman_start","version":"5.3.2"}
{"timestamp":"2026-12-12T10:02:30Z","event":"newman_complete","exit_code":0}
{"timestamp":"2026-12-12T10:02:35Z","event":"cleanup_distributor","script":"cleanup_distributor.sh","exit_code":0}
{"timestamp":"2026-12-12T10:02:36Z","event":"allure_report_generated","path":"allure-results/"}
```

## Postcondition

- newman-results.json is valid JSON (parseable)
- normalized-results.yaml is valid YAML with run_id, results[], summary
- All cleanup scripts executed with exit code 0
- Allure report generated in allure-results/
- evidence.jsonl documents every step

## Readiness

**Result: READY** if:
- Newman exited with code 0 OR only non-critical failures
- All cleanup scripts idempotent-verified
- Normalization successful (all TC have results)
- Allure report generated

**Result: NOT_READY** if:
- Newman crashed or connectivity failed
- Cleanup script failed non-idempotently
- Normalization incomplete

## Evidence

Stored in `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T06/`:
- newman-results.json (raw Newman output)
- normalized-results.yaml (normalized results)
- allure-results/ (HTML report)
- evidence.jsonl (execution trace)

**Gate proposal evidence_ref:** ["newman-results.json", "normalized-results.yaml", "allure-results/index.html"]

## Bloqueo

Gates **block handoff** if:
- Newman failed to execute
- Cleanup verification failed
- Results not normalizable

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 6 (T06), section 12 (CI/CD), section 13 (PA acceptance criteria)
