# Output Path Policy — Automation Reviewer (T05)

## Artifact Locations

| Artifact | Path |
|---|---|
| **Review Report** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T05/automation-review-report.yaml` |
| **Evidence** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T05/evidence.jsonl` |

## Handoff to T06

T05 produces:
1. automation-review-report.yaml (review findings) → evidence for G5
2. evidence.jsonl (audit logs) → traceability

**Gate G5 approval required before T06 starts.**

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 10 (pathmap), section 7 (gate G5)
