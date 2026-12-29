# Output Path Policy — Newman Executor (T06)

## Artifact Locations

| Artifact | Path |
|---|---|
| **Newman Results (raw)** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T06/newman-results.json` |
| **Normalized Results** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T06/normalized-results.yaml` |
| **Allure Report** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T06/allure-results/` |
| **Evidence** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T06/evidence.jsonl` |

## Handoff to Report & Marketplace

T06 produces final execution results:
1. newman-results.json (raw Newman output)
2. normalized-results.yaml (STD-RUN-001 format)
3. allure-results/ (HTML report with charts)
4. evidence.jsonl (audit trail)

**All results ready for archival and marketplace distribution.**

**Gate G6 approval marks end of execution pipeline.**

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 10 (pathmap), section 7 (gate G6)
