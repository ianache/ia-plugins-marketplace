# Technical Guidance — Newman Executor (T06)

## Newman Installation & Versioning

```bash
npm install -g newman newman-reporter-allure
newman --version  # Verify: 5.3.2 or later
```

## Execution Command

```bash
newman run postman.json \
  --environment env.json \
  --reporters json,allure \
  --reporter-json-export newman-results.json \
  --reporter-allure-export allure-results \
  --reporter-allure-resultsdir allure-results \
  --bail on-failure \
  --timeout 60000 \
  --delay-request 100
```

**Flags explained:**
- `--bail on-failure`: Stop on first failure (optional; use `on-request-timeout` for resilience)
- `--timeout 60000`: 60s per request timeout
- `--delay-request 100`: 100ms delay between requests (avoid rate limit)

## Result Normalization

**Input (newman-results.json):**
```json
{
  "run": {
    "stats": {
      "tests": {"total": 15, "pending": 0, "failed": 0}
    },
    "executions": [
      {
        "id": "req_001_setup",
        "name": "TC-001-Setup-create-test-distributor",
        "response": {"code": 200, "time": 150},
        "assertions": [
          {
            "assertion": "Status code is 200",
            "error": null
          }
        ]
      }
    ]
  }
}
```

**Conversion logic:**
1. Parse newman-results.json
2. Extract TC-ID from request name: `TC-001-Setup-create-test-distributor` → `TC-001`
3. Map request phases (Setup, Execute, Verify, Teardown) to TC result
4. Aggregate: TC-001 = all 4 phases must succeed for status=PASS
5. Output normalized-results.yaml with run_id, test_run_id, results[], summary

## Cleanup Verification

After execution, verify cleanup:

```bash
for cleanup_script in cleanup_*.sh; do
  echo "Running $cleanup_script --run-id $TEST_RUN_ID"
  bash "$cleanup_script" --run-id "$TEST_RUN_ID"
  if [ $? -eq 0 ]; then
    echo "Cleanup idempotent: OK"
  else
    echo "ERROR: Cleanup failed" >> evidence.jsonl
    exit 1
  fi
done
```

**Idempotence check:** Cleanup script returns exit code 0 when:
- Resources found and deleted
- Resources already deleted (no-op)

**Failure:** Only if script crashes or dependencies missing.

## Allure Integration

Allure transforms Newman JSON → HTML dashboard:

```bash
allure generate allure-results -o allure-results/html
```

Output: `allure-results/html/index.html` with:
- Test execution timeline
- Pass/fail pie chart
- Test categorization (by TC-ID)
- Error messages and attachments

## CI/CD Integration (.gitlab-ci.yml)

```yaml
test_execution:
  stage: test
  script:
    - cd $CI_PROJECT_DIR/plugins/postman-test-automation
    - export TEST_RUN_ID=$(uuidgen)
    - newman run assets/postman.json 
        --environment ci-env.json 
        --reporters json,allure
    - allure generate allure-results -o allure-results/html
  artifacts:
    when: always
    paths:
      - allure-results/
      - newman-results.json
      - normalized-results.yaml
    reports:
      junit: allure-results/junit.xml
  allow_failure: false
```

## Error Handling Strategy

| Error | Recovery |
|---|---|
| **Newman crash** | Log to evidence.jsonl, exit with error code, don't propose G6 |
| **API timeout** | Retry up to 3x with exponential backoff; log to evidence.jsonl |
| **Cleanup failure** | Log error; defer to external (DBA can run cleanup query) |
| **Assertion failure** | Record in normalized-results.yaml; test fails but execution continues |

## Minimal T06 Example

**Input:**
- postman.json with TC-001 (4 requests: Setup, Execute, Verify, Teardown)
- env.json with base_url, auth_token

**Execution:**
```bash
newman run postman.json --environment env.json --reporters json,allure
```

**Output:**
- newman-results.json: 4 requests, all passed
- normalized-results.yaml: TC-001 status=PASS
- allure-results/: HTML report with 1 TC passed
- evidence.jsonl: 4 lines (newman_start, 2 cleanup events, allure_generated)

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 12 (CI/CD, Newman normalization)
