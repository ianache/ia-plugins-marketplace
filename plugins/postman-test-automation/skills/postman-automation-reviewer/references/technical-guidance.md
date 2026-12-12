# Technical Guidance — Automation Reviewer (T05)

## Review Checklist

### 1. Schema Validation
- postman.json is valid JSON
- Passes JSON Schema for Collection v2.1
- All required fields present (info, item, variable)

### 2. Secrets Audit
- No hardcoded credentials (tokens, passwords)
- Use variables for sensitive values: `{{auth_token}}`, `{{api_key}}`
- No PII in request bodies/descriptions

### 3. Oracle Coverage
- Each TC oracle is mapped to an Assertion
- Assertions are in Chai syntax (pm.test, pm.expect)
- No missing or vague assertions

### 4. Test Independence
- TCs don't depend on other TCs' results
- Each TC uses unique test_run_id
- No shared state between TCs

### 5. Cleanup Validation
- Each TC has cleanup procedure
- Cleanup script exists and is executable
- Cleanup is idempotent

## Automation Review Report

Output file: `automation-review-report.yaml`

```yaml
review_findings:
  - check: "Collection JSON Schema Valid"
    result: PASS
    details: "postman.json conforms to Collection v2.1 schema"
  
  - check: "No Hardcoded Secrets"
    result: PASS
    details: "All sensitive values use variables"
  
  - check: "Oracle Coverage Complete"
    result: PASS
    details: "All 15 TC oracles mapped to assertions"
  
  - check: "Test Independence"
    result: PASS
    details: "Each TC uses unique test_run_id, no cross-dependencies"
  
  - check: "Cleanup Procedures Valid"
    result: PASS
    details: "5 cleanup scripts found and verified"
```

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 6 (T05)
