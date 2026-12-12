# Automation Reviewer Contract (T05)

## Gate: G5 — Automation Quality Ready

**Task:** postman-automation-reviewer

**Activation:** T04 (Test Case Automator) generates postman.json and tc-request-mapping.yaml with G4 approved.

## Procedure

1. Validate postman.json against Postman Collection v2.1 schema
2. Audit Tests scripts for hardcoded credentials or secrets
3. Verify oracle-to-assertion mapping (tc-request-mapping.yaml)
4. Check test independence (no cross-TC dependencies)
5. Validate cleanup procedures referenced
6. Generate automation-review-report.yaml
7. Propose G5

## Outputs

**automation-review-report.yaml:**
```yaml
run_id: RUN-20261211-001
review_status: READY
findings:
  - category: schema_validation
    result: PASS
  - category: secrets_audit
    result: PASS
  - category: oracle_coverage
    result: PASS
  - category: independence_check
    result: PASS
```

## Bloqueo

Gates **block T06** if:
- Collection invalid JSON/schema
- Credentials or secrets found
- Oracle-assertion mismatch
- TC dependencies detected

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 6 (T05), gate G5
