# Output Path Policy — Test Case Automator (T04)

## Artifact Locations

| Artifact | Path |
|---|---|
| **Postman Collection** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T04/postman.json` |
| **TC-Request Mapping** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T04/tc-request-mapping.yaml` |
| **Evidence** | `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T04/evidence.jsonl` |

## Naming Conventions

### Postman Collection (postman.json)

Filename: `postman.json` (standard Postman export format)

Structure:
```
Collection
├── info (name, description, version)
├── item[] (folders/requests)
└── variable[] (baseUrl, auth_token, etc.)
```

Folder naming: `[Service Name] - [Feature]` (e.g., "Distributor Management - Registration")

### Request Naming

Pattern: `[TC-ID]-[PHASE]-[Brief Description]`

Examples:
- `TC-001-Setup-create-test-distributor`
- `TC-001-Execute-register-distributor`
- `TC-001-Verify-distributor-created`
- `TC-001-Teardown-cleanup`

### TC-Request Mapping

Filename: `tc-request-mapping.yaml`

Links each TC to its request IDs with oracle source citations.

## Handoff to T05

T04 produces:
1. postman.json (Collection) → passed to T05 for review
2. tc-request-mapping.yaml (traceability) → evidence for G4 gate
3. evidence.jsonl (validation logs) → shows oracle preservation checks

**Gate G4 approval required before T05 starts.**

---

**Specification:** postman-test-automation-spec-v0.1.0.md section 10 (pathmap), section 7 (gate G4)
