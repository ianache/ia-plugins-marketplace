# Output Path Policy — Orchestrator Skill

## Artifact Naming and Location

### execution-plan.yaml

**Path:** `.iap_kbm/postman-test-automation/runs/<run-id>/execution-plan.yaml`

**Content:**
- DAG specification (task dependencies)
- Task assignments (skill, owner, version, inputs, gate_id)
- Gate definitions (criteria, evidence_required)
- Mode, product, microservice, branch, commit_sha for reproducibility

**Format:** YAML, valid per OpenAPI schema (see contracts/output.schema.json)

**Ownership:** Orchestrator creates, never modified by downstream tasks

**Retention:** Archived with run results (30+ days)

### task-ledger.yaml

**Path:** `.iap_kbm/postman-test-automation/runs/<run-id>/task-ledger.yaml`

**Content:**
- Status tracking for each task (not_started → in_progress → completed or blocked)
- Timestamps: assigned_at, started_at, completed_at
- Results: result (READY/CONDITIONAL/NOT_READY/ERROR), evidence_ref, errors
- Owner per task

**Format:** YAML, valid per schema

**Ownership:** Orchestrator creates; downstream tasks append status updates

**Retention:** Archived with run results

### gate-register.yaml

**Path:** `.iap_kbm/postman-test-automation/runs/<run-id>/gate-register.yaml`

**Content:**
- Full state for all gates G0–G6:
  - `task`: Which task feeds this gate
  - `criteria`: Acceptance criterion (string)
  - `checks[]`: Automated verifications (name, status, evidence)
  - `proposal`: Result of checks (READY/CONDITIONAL/NOT_READY), timestamp, proposed_by
  - `decision`: Human approval (result, decision_ref, timestamp, notes)
  - `deferred_items`: Blockers requiring human decision

**Format:** YAML

**Ownership:** Orchestrator creates G0; downstream tasks propose Gn; human approves

**Retention:** Permanent (audit trail)

## Run ID Generation

**Format:** `RUN-<YYYYMMDD>-<sequence>`

**Examples:**
- `RUN-20261211-001` (first run on 2026-12-11)
- `RUN-20261211-002` (second run, same day)
- `RUN-20261212-001` (next day, sequence resets)

**Uniqueness:** Global across all plugin runs. No two executions share the same ID.

**Generation:** Orchestrator generates at G0, persists in all three YAML files.

## Directory Structure

```
.iap_kbm/postman-test-automation/runs/
└── <run-id>/
    ├── execution-plan.yaml         ← Orchestrator
    ├── task-ledger.yaml            ← Orchestrator (updated by downstream tasks)
    ├── gate-register.yaml          ← Orchestrator (updated by downstream tasks + human)
    │
    ├── gates/
    │   ├── G0-proposal.yaml        ← Orchestrator proposes
    │   ├── G0-decision.yaml        ← Human approves
    │   ├── G1-proposal.yaml        ← T01 proposes
    │   ├── G1-decision.yaml        ← Human approves
    │   └── ... (G2–G6)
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
        │   └── cleanup-strategy.yaml
        ├── T04/
        │   ├── postman.json (copy)
        │   ├── tc-request-mapping.yaml
        │   └── evidence.jsonl
        ├── T05/
        │   ├── automation-review-report.yaml
        │   └── findings.jsonl
        └── T06/
            ├── newman-results.json
            ├── normalized-results.yaml
            └── evidence.jsonl
```

## Naming Conventions per Task

| Task | Key Artifacts | Naming Pattern |
|---|---|---|
| T01 | automation-context.yaml, test-impact-matrix.yaml | `<run-id>-context.yaml`, `<run-id>-impact-matrix.yaml` |
| T02 | collection-design.yaml, suite-manifest.yaml | `<run-id>-collection-design.yaml`, `<run-id>-suite-manifest.yaml` |
| T03 | test-data-manifest.yaml, cleanup-strategy.yaml | `<run-id>-tda.yaml`, `<run-id>-cleanup.yaml` |
| T04 | postman.json, tc-request-mapping.yaml | `<run-id>-postman.json`, `<run-id>-tc-mapping.yaml` |
| T05 | automation-review-report.yaml | `<run-id>-review-report.yaml` |
| T06 | newman-results.json, normalized-results.yaml | `<run-id>-newman.json`, `<run-id>-normalized.yaml` |

## Handoff: Orchestrator to T01

Orchestrator creates three files at `.iap_kbm/postman-test-automation/runs/<run-id>/`:
1. execution-plan.yaml (full)
2. task-ledger.yaml (all tasks initialized with status: not_started)
3. gate-register.yaml (G0 proposal complete, decision awaiting)

T01 (and all downstream tasks) read from these files to:
- Understand their role (task ID, skill name, owner)
- Receive input specifications (sources, previous outputs)
- Know their gate ID (which gate proposal to generate)
- Understand the DAG (dependencies, parallelization)

---

**Specification:** `postman-test-automation-spec-v0.1.0.md` section 10, OUTPUT-PATH-POLICY.md
