# Artifact Routing Guide (Pathmap)

**Reference for:** Placing and locating automation artifacts across the codebase.

## Primary Artifact Locations

| Artifact | Path | Responsible Task | Purpose |
|---|---|---|---|
| **Postman Collection** | `codebase/<service>/test/functional/postman.json` | T04 | Automated test cases in Postman v2.1 format |
| **Test Data** | `codebase/<service>/test/functional/data/` | T03 | Fixtures, factories, test datasets |
| **Suite Manifest** | `codebase/<service>/test/functional/suites/manifest.yaml` | T02 | Suite definitions for execution (MVP 2+) |
| **Recovery Scripts** | `codebase/<service>/test/functional/scripts/` | T03 | External cleanup and recovery logic |
| **QA Compatible Report** | `<pack>/automated-tests/postman/<service>/postman-automation-report.yaml` | T05/T06 | Report consumable by QA-Design |
| **Run Control** | `.iap_kbm/postman-test-automation/runs/<run-id>/` | Orchestrator | Execution plan, gates, task outputs |
| **Newman Results** | `.iap_kbm/postman-test-automation/runs/<run-id>/newman/` | T06 | Raw Newman JSON, results (MVP 3+) |
| **Allure Reports** | `allure-results/postman/<service>/` | T06 | HTML test reports (MVP 3+) |

## Run Control Structure

Each execution creates a directory under `.iap_kbm/postman-test-automation/runs/<run-id>/`:

```
<run-id>/
├── execution-plan.yaml          ← Task DAG, assignments
├── task-ledger.yaml             ← Status tracking
├── gate-register.yaml           ← Gate proposals and decisions
│
├── gates/
│   ├── G0-proposal.yaml
│   ├── G1-proposal.yaml
│   ├── G1-decision.yaml         ← If approved, decision recorded here
│   └── ...
│
└── tasks/
    ├── T01/
    │   ├── automation-context.yaml
    │   ├── test-impact-matrix.yaml
    │   └── evidence.jsonl
    ├── T02/
    │   ├── collection-design.yaml
    │   ├── suite-manifest.yaml
    │   └── evidence.jsonl
    ├── T03/
    │   ├── test-data-manifest.yaml
    │   ├── cleanup-strategy.yaml
    │   └── evidence.jsonl
    ├── T04/
    │   ├── postman.json
    │   ├── tc-request-mapping.yaml
    │   └── evidence.jsonl
    ├── T05/
    │   ├── automation-review-report.yaml
    │   ├── findings.jsonl
    │   └── evidence.jsonl
    └── T06/
        ├── newman-results.json
        ├── normalized-results.yaml
        └── evidence.jsonl
```

## Naming Conventions

### Run ID Format

`RUN-<YYYYMMDD>-<sequence>`

**Examples:**
- `RUN-20261211-001` (first run on 2026-12-11)
- `RUN-20261211-002` (second run same day)

**Uniqueness:** Run ID is globally unique. No two executions share the same ID.

### Service Names

Microservice directory names follow codebase conventions. Examples:
- `customer-service` → `codebase/customer-service/test/functional/postman.json`
- `order-api` → `codebase/order-api/test/functional/postman.json`

### Pack Identifiers

Engineering packs follow release naming. Examples:
- `cgo-engineering-pack-v1.0`
- `cgo-postman-automation-mvp2`

## Variable Resolution

Placeholders are resolved at execution time:

| Placeholder | Resolved From | Example |
|---|---|---|
| `<run-id>` | Orchestrator generates | `RUN-20261211-001` |
| `<service>` | execution-plan.yaml → microservice | `customer-service` |
| `<pack>` | execution-plan.yaml → pack/product | `cgo-engineering-pack-v1.0` |
| `${CLAUDE_PLUGIN_ROOT}` | Plugin root (computed) | `plugins/postman-test-automation/` |

## Synchronization with Code

**Collection paths:** Point to the actual codebase where microservices live. Example: If `customer-service` is at `services/customer-service/`, then:
```
codebase/customer-service/test/functional/postman.json
↓
services/customer-service/test/functional/postman.json
```

**Data paths:** Relative to service root. Example:
```
codebase/customer-service/test/functional/data/
↓
services/customer-service/test/functional/data/
```

## Security & Sensitive Data

**Collection artifacts (`postman.json`):**
- Never commit hardcoded tokens or passwords
- Use variables: `{{auth_token}}`, `{{api_key}}`
- Provide values via environment files or CI/CD secrets

**Run control artifacts (`.iap_kbm/`):**
- Not committed to git-ignore (`.iap_kbm/`)
- Contain sensitive evidence (logs, error messages)
- Cleaned up after execution or archived per retention policy

## Pathmap Updates

Changes to this routing require:
1. Update `pathmap.json` (machine-readable)
2. Update `pathmap.md` (this file, human-readable)
3. Update `OUTPUT-PATH-POLICY.md` if affecting artifact owners
4. SemVer bump to plugin version

---

**Last updated:** 2026-12-11
**Plugin:** `postman-test-automation` v0.1.0
**Standard:** `STD-OKF-001-v0.4.0-stable`
