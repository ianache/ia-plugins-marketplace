# Orchestrator Skill Contract

## Gate: G0 — Scope & Authorization

**Task:** postman-automation-orchestrator

**Activation:** Solicitud de automatización Postman/Newman con modo, alcance y fuentes.

## Inputs

**Object signature (JSON):**
```json
{
  "product": "string (product code, e.g., 'cgo')",
  "microservice": "string (microservice name, e.g., 'customer-service')",
  "mode": "enum: greenfield | brownfield | evolution | regression",
  "branch": "string (must be 'feature/postman-test-automation')",
  "commit_sha": "string (7–40 hex chars, for reproducibility)",
  "sources": {
    "fdt": "string (FDT document path or git ref)",
    "openapi": "string (OpenAPI spec path or git ref)",
    "qtd": "string (optional for greenfield; QTD document path)",
    "tc_list": "array of string (TC IDs to automate, e.g., ['TC-001', 'TC-002'])"
  },
  "permissions": {
    "execute": "boolean (can run tasks)",
    "approve_gates": "boolean (can approve gates)",
    "create_collection": "boolean (can create/modify Collection)"
  },
  "authorization": {
    "actor": "string (human actor requesting, e.g., 'qa-lead')",
    "timestamp": "ISO-8601 (request time)"
  }
}
```

## Artefactos requeridos de qa-design

El plugin no define casos de prueba ni datos de prueba de QA: los consume. Antes de G0 verifica que el run tiene estos artefactos, producidos por el orquestador de `qa-design` para la superficie API del microservicio:

| Artefacto | Tipo | Producido por | Uso en Postman |
|---|---|---|---|
| Casos de prueba aprobados | TC | qa-design (diseño de pruebas aprobado) | `tc_list` y carpetas `RF##` |
| `test-data-manifest.yaml` | manifiesto | qa-design (`qa-agentic-test-engineer`) | `test_data_manifest` (rutas de fixtures) |
| TDA-OKF por activo de datos | TDA | qa-design (`qa-agentic-test-engineer`) | origen de datos; PTA los referencia |

Si falta algún artefacto, G0 queda BLOQUEADO y el orquestador escribe `tasks/T00/qa-request.yaml` con el `api_id`, los artefactos faltantes y el run de origen. El orquestador de qa-design consume esa petición y produce los artefactos antes de reactivar el subordinado `SUB-<ms>-FUN`. Postman no genera estos artefactos por su cuenta.

## Precondition

- Branch name matches exactly `feature/postman-test-automation` (no typos, no detached HEAD).
- Commit SHA exists in repository and is reachable from origin.
- FDT and OpenAPI resolve to valid, parseable documents (JSON/YAML).
- Mode is one of: greenfield, brownfield, evolution, regression.
- For brownfield/evolution/regression: Baseline Collection (prior commit) is available.
- Permissions object is populated (all three fields present).

## Procedure

1. **Validate Scope:**
   - Check branch name: `git rev-parse --abbrev-ref HEAD` = `feature/postman-test-automation`
   - Resolve commit SHA: `git rev-parse <commit_sha>`
   - If anything fails → `result: NOT_READY`, error message in gate-register.

2. **Resolve Sources:**
   - Fetch FDT from `sources.fdt` (parse and validate structure)
   - Fetch OpenAPI from `sources.openapi` (parse and validate v3.0+ or Swagger 2.0)
   - Fetch QTD from `sources.qtd` if provided (parse and validate)
   - Resolve TC list: for each TC ID, verify it exists in QTD or is a known ID
   - If any source fails to resolve → `result: UNCERTAIN`, list missing sources

3. **Classify Mode:**
   - Greenfield: FDT new, TC new, no baseline Collection
   - Brownfield: Existing Collection (from prior commit), new FDT/TC to map
   - Evolution: Baseline Collection (from tag/commit), delta FDT/TC
   - Regression: Existing Collection, regression suite (no code changes)

4. **Build DAG (no cycles):**
   ```
   G0 → T01 → G1 → T02 → G2 ─┐
                 └→ T03 → G3 ─┴→ T04 → G4 → T05 → G5 → T06 → G6
   ```
   - Every mode uses same DAG structure
   - T02 (Collection Designer) depends on T01 output
   - T03 (Test Data Manager) depends on T01 output
   - T04 depends on both T02 and T03 (parallelizable up to this point)
   - Verify: No cycles (topological sort succeeds)

5. **Initialize Task List:**
   - For each Ti (i=1..6): Create task object with:
     - `id`: "T<i>"
     - `skill`: official skill name (e.g., "postman-context-impact-analyzer")
     - `version`: "0.1.0" (MVP 1)
     - `owner`: "qa-agentic-test-engineer" or other actor (default: propagate from authorization.actor)
     - `inputs`: Map from execution-plan (resolved at task invocation)
     - `gate_id`: "G<i>"
     - `depends_on`: List of task IDs this task waits for

6. **Initialize Gate Register:**
   - For each gate Gj (j=0..6):
     - `id`: "G<j>"
     - `task`: task responsible (or "orchestrator" for G0)
     - `criteria`: Human-readable acceptance criterion
     - `checks`: List of automated checks (name, status, evidence)
     - `proposal`: Initially `result: null`, awaiting checks
     - `decision`: Initially `result: null`, awaiting human approval

7. **Run Gate G0 Checks:**
   - `branch_authorized`: Pass if branch == `feature/postman-test-automation`
   - `sources_resolved`: Pass if all sources fetch successfully
   - `permissions_granted`: Pass if all three permission flags are true
   - Set gate proposal: `result: READY` if all pass; `result: UNCERTAIN` if any are false

8. **Emit Outputs:**
   - Write execution-plan.yaml
   - Write task-ledger.yaml (all tasks with status: not_started)
   - Write gate-register.yaml (G0 proposal complete, awaiting decision)

## Outputs

**execution-plan.yaml**
- `run_id`: Generated UUID (format: `RUN-<YYYYMMDD>-<sequence>`)
- `mode`: Classified mode (greenfield, brownfield, evolution, regression)
- `product`, `microservice`, `branch`, `commit_sha`: From inputs
- `tasks`: Array of task objects (T01–T06) with full definitions
- `dag`: Object mapping task_id → list of task_id dependencies
- `gates`: Array of gate objects (G0–G6) with criteria and evidence_required

**task-ledger.yaml**
- `run_id`: Same as execution-plan
- `tasks`: Array of task tracking records:
  - `id`: "T<i>"
  - `task_name`: Official skill name
  - `status`: "not_started"
  - `owner`: Assigned actor
  - `assigned_at`: Timestamp
  - `started_at`, `completed_at`: null initially
  - `result`, `evidence_ref`: null initially
  - `errors`: empty array

**gate-register.yaml**
- `run_id`: Same
- `gates`: Array with full state for G0–G6
- For G0 specifically:
  - `proposal.result`: "READY" (pending human decision)
  - `proposal.timestamp`: ISO-8601 when proposal generated
  - `proposal.proposed_by`: "orchestrator"
  - `proposal.checks`: Details of each check (branch, sources, perms)
  - `decision.result`: null (awaiting human)
  - `decision.decision_ref`: null (awaiting human: human:<actor>)

## Postcondition

- execution-plan.yaml is a valid YAML file parseable to execution plan object
- task-ledger.yaml is valid YAML with all tasks initialized
- gate-register.yaml is valid YAML with G0 proposal generated
- DAG is acyclic (can be topologically sorted)
- All task IDs are unique (T01–T06, no duplicates)
- All gate IDs are unique (G0–G6, no duplicates)
- No task appears in its own dependency list (no self-loops)

## Readiness

**Result: READY** if:
- G0 checks all pass (branch OK, sources resolved, permissions granted)
- AND execution-plan.yaml, task-ledger.yaml, gate-register.yaml exist and are valid YAML
- AND gate proposal in gate-register explicitly states `result: READY`

**Result: CONDITIONAL** if:
- Some checks pass, some fail (e.g., source resolved but permissions missing)
- AND gate proposal lists specific blockers (deferred_items with decision_ref required)

**Result: NOT_READY** if:
- Any check fails and cannot be remedied (e.g., branch wrong, commit doesn't exist)

## Evidence

Stored in `.iap_kbm/postman-test-automation/runs/<run-id>/`:
- `execution-plan.yaml` (proves plan exists and is valid)
- `task-ledger.yaml` (proves tasks initialized)
- `gate-register.yaml` (proves G0 checks run, proposal generated)

**Gate proposal evidence_ref:** ["execution-plan.yaml", "task-ledger.yaml", "gate-register.yaml"]

## Bloqueo (Blocking Conditions)

Gates **block dependent tasks** if:
- `decision.result` is not `APPROVED`
- `decision.decision_ref` does not contain `human:`

T01 (and all downstream T02–T06) cannot start until:
- G0.decision.result == "APPROVED"
- G0.decision.decision_ref == "human:<some-actor>"
- G0.decision.timestamp is set (non-null)

## Handoff to T01

Orchestrator passes to T01:
1. `execution-plan.yaml` (full plan)
2. `gate-register.yaml` (G0 decision recorded)
3. `run_id` (for file naming)
4. T01 consumes execution-plan → automation-context.yaml, test-impact-matrix.yaml → proposes G1

---

**Specification:** `postman-test-automation-spec-v0.1.0.md` section 6, 7
**Standard:** `STD-RUN-001` (run lifecycle)
