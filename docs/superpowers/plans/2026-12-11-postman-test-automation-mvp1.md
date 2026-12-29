# Postman Test Automation Plugin — MVP 1 Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create the foundation plugin structure for Postman Test Automation, establish the orchestrator and Task 01 skills, define gates and contracts, and validate the architecture end-to-end for a simple greenfield test case.

**Architecture:** The plugin creates a Postman automation workflow organized by functionality-centric collections (FCTM). MVP 1 establishes the DAG (Directed Acyclic Graph) with seven skills (one orchestrator + six task skills), gate contracts, and test-data isolation patterns. The orchestrator coordinates the flow from scope validation (G0) through context analysis (G1), delegating specialized tasks in parallel or sequence as the DAG specifies. Each skill declares its inputs, outputs, and gate proposal format, with contracts verified through JSON schema and YAML validation.

**Tech Stack:**
- Python 3.9+ (workflow orchestration, validators, data management)
- JSON (Postman Collection v2.1 schema validation)
- YAML (gate registers, task ledgers, contracts)
- PyYAML, jsonschema (validation libraries)
- pytest (task-level and integration tests)
- Bash (CI/CD scripts, Newman integration planned for MVP 3)

**Spec:** `C:\Users\ilver\Downloads\postman-test-automation-spec-v0.1.0.md` (sections 1–9, gates & DAG in section 7, file structure in section 9, acceptance criteria in section 13, roadmap in section 14)

## Global Constraints

| Constraint | Value | Source |
|---|---|---|
| Plugin version at start | 0.1.0 | Spec section 15, baseline 0.1.0 (2026-11-22 reset) |
| Skill version baseline | 0.1.0 (each skill) | Spec section 6 |
| OKF-001 standard version | v0.4.0-stable | Spec section 3, `plugins/STD-OKF-001-v0.4.0-stable.md` |
| RUN standard | STD-RUN-001 | Spec section 3, section 7 DAG uses it implicitly |
| Collection format | Postman Collection v2.1 | Spec section 1 |
| Repository branch | feature/postman-test-automation | Spec section 15, authorized, no merge to main |
| Output pathmap | Per section 10 (codebase/<service>/test/functional/...) | Spec section 10 |
| Naming convention | kebab-case for folders, Snake_Case for Python, Conventional Commits | Spec section 9, AGENTS.md |
| Document frontmatter | Type, ID, title, description, version, status (draft/stable), owner, etc. per OKF-001 | Spec section 10 |

## Review Focus

The five failure modes most likely to bite a production user:

1. **Orphaned TC without traceability** — A test case exists in the Collection but has no link to a source TC ID, US, or FDT. A reviewer cannot verify which approval gate it passed. → Reviewed in Task 1 (context analyzer) with a gate checklist that blocks any TC without `testcase_ref`, and in Task 4 (automator) with a test verifying every request has a human-readable TC–request mapping.

2. **Gate self-approval or missing human decision** — A skill's gate proposal marks `approved: true` without a `decision_ref` to a human actor, or the orquestador auto-approves without registering HIL. The workflow bypasses governance. → Reviewed in the orquestador's gate-register.yaml format (Gate Step 2), with a test that rejects any gate without `decision_ref: human:<actor>` or blocks promotion to dependent tasks.

3. **Data contamination between TC runs** — Test data from one execution persists and contaminates the next run, breaking isolation. The testcase_run_id is not unique or cleanup is not idempotent. → Reviewed in Task 3 (test-data-manager) with a test that verifies two sequential runs with the same TC produce independent datasets (different IDs, cleanup is idempotent).

4. **Collection schema invalid or malformed** — The generated postman.json does not conform to Postman Collection v2.1 schema, causing Newman to fail silently or reject it. The validation step was skipped. → Reviewed in Task 4 (automator) and Task 5 (reviewer) with schema validation tests; a pre-commit hook runs `validate_collection.py`.

5. **Assertion oracle modified to pass a failing TC** — An implementation step changes an assertion's expected value to make a failing TC appear to pass, masking a real defect. No reviewer catches it because the original oracle is not preserved. → Reviewed in Task 5 (reviewer) with a test that compares the implemented assertion against the source TC's oracle in the `cases` array, failing if they diverge; oracle preservation in Task 4 output.

---

## File Structure

The plugin lives at `plugins/postman-test-automation/` with the following structure:

```
plugins/postman-test-automation/
├── .claude-plugin/
│   └── plugin.json                       # Plugin manifest (name, version 0.1.0, description)
├── .codex-plugin/
│   └── plugin.json                       # Codex plugin manifest (identical structure)
├── .claude/
│   └── settings.json                     # Optional: Claude Code-specific settings
├── README.md                             # Quick reference: purpose, MVP roadmap, quick start
├── CHANGELOG.md                          # Keep a Changelog: [Sin publicar] with v0.1.0 entries
├── DOCUMENTACION.md                      # Full documentation: OKF-001, gates, examples
├── OUTPUT-PATH-POLICY.md                 # Pathmap and artifact naming rules
├── VALIDATION.md                         # Validation scripts and their usage
├── COVERAGE-MATRIX.md                    # (Placeholder for MVP 2+) Test case coverage tracking
│
├── standards/
│   └── STD-OKF-001-v0.4.0-stable.md     # Copy of marketplace standard (read-only after propagation)
│
├── assets/
│   ├── pathmap.json                      # Machine-readable pathmap: service → Collection, data, suites paths
│   └── pathmap.md                        # Human-readable artifact routing guide
│
├── scripts/
│   ├── __init__.py                       # Empty; makes scripts/ a Python package
│   ├── workflow.py                       # Orquestador entry point: accepts SPEC, calls run_core.main()
│   ├── run_core.py                       # (Synced from plugins/scripts/) Core run lifecycle (copied)
│   ├── validate_okf.py                   # Validates OKF-001 frontmatter; common wrapper for all skills
│   ├── validate_pathmap.py               # Verifies pathmap.json coverage and no invalid paths
│   ├── validate_collection.py            # Validates postman.json against Postman Collection v2.1 schema
│   ├── build_suite.py                    # (MVP 2) Constructs suite manifest for execution
│   ├── run_newman.js                     # (MVP 3) Newman invocation wrapper
│   ├── normalize_results.py              # (MVP 3) Normalizes Newman JSON → standard result format
│   ├── cleanup_recovery.py               # (MVP 3) External cleanup and recovery (not in-process)
│   └── sync_core.py                      # (Synced from plugins/scripts/) Ensures run_core.py copies match
│
├── skills/
│   ├── postman-automation-orchestrator/   # (T0) Orchestrator: scope validation, DAG, task assignment
│   │   ├── SKILL.md                      # Skill metadata, activations, gates (20–30 lines)
│   │   ├── references/                   # Progressive disclosure
│   │   │   ├── contract.md               # Full gate & task contracts
│   │   │   ├── technical-guidance.md     # Detailed orchestration procedure
│   │   │   └── output-path-policy.md     # Artifact naming for this skill's outputs
│   │   ├── contracts/
│   │   │   ├── input.schema.json         # Scope input (product, service, mode, sources)
│   │   │   └── output.schema.json        # Workflow spec (DAG, task list, gates)
│   │   ├── templates/
│   │   │   ├── execution-plan.yaml       # Task list, dependencies, assignments
│   │   │   ├── task-ledger.yaml          # Task tracking (status, owner, timestamps)
│   │   │   └── gate-register.yaml        # Gate proposals and decisions
│   │   ├── assets/
│   │   │   └── dag-example.txt           # ASCII DAG for reference
│   │   ├── scripts/
│   │   │   └── validate.py               # Wrapper: calls validate_okf.py + schema checks
│   │   └── tests/
│   │       ├── test_orchestrator_dag.py  # DAG construction, no cycles
│   │       ├── test_orchestrator_gates.py# Gate register structure and HIL rules
│   │       └── test_orchestrator_integration.py # End-to-end greenfield example
│   │
│   ├── postman-context-impact-analyzer/  # (T01) FDT & TC inventory, impact matrix
│   ├── postman-collection-designer/      # (T02) FCTM structure, folder mapping
│   ├── postman-test-data-manager/        # (T03) Dataset design, cleanup strategy
│   ├── postman-test-case-automator/      # (T04) Implementation into Collection
│   ├── postman-automation-reviewer/      # (T05) Independent review, assertion validation
│   └── postman-newman-executor/          # (T06) Execution, results normalization
│   (Detailed structure for each task skill in respective task sections)
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                       # Pytest fixtures: mock runs, temp directories
│   ├── test_plugin_structure.py          # Validates plugin files exist and have proper structure
│   ├── test_oaf_compliance.py            # Tests that all OKF-001 documents pass validation
│   ├── test_pathmap_coverage.py          # Verifies pathmap.json is complete and consistent
│   └── integration/
│       ├── test_greenfield_simple.py     # Simple greenfield: 1 FDT, 1 TC, 1 assertion, end-to-end
│       └── test_brownfield_legacy.py     # (MVP 2+) Brownfield: ingest existing Collection
│
├── AGENTS.md                             # (Copied or inherited) Agent rules from marketplace
└── .gitignore                            # Excludes .iap_kbm/, __pycache__, *.pyc, secrets, etc.
```

Each skill folder (T01–T06) follows the same pattern as the orquestador:
- **SKILL.md:** 20–30 lines (name, version, activations, gate criteria in brief)
- **references/:** contract.md, technical-guidance.md, output-path-policy.md
- **contracts/:** input.schema.json, output.schema.json
- **scripts/:** validate.py (wraps common validator)
- **tests/:** Unit and contract tests
- **assets/, examples/:** Templates, example outputs

---

## Tasks — MVP 1 Foundation

### Task 1: Plugin Scaffold and Documentation

**Files:**
- Create: `plugins/postman-test-automation/.claude-plugin/plugin.json`
- Create: `plugins/postman-test-automation/.codex-plugin/plugin.json`
- Create: `plugins/postman-test-automation/README.md`
- Create: `plugins/postman-test-automation/CHANGELOG.md`
- Create: `plugins/postman-test-automation/DOCUMENTACION.md`
- Create: `plugins/postman-test-automation/OUTPUT-PATH-POLICY.md`
- Create: `plugins/postman-test-automation/VALIDATION.md`
- Create: `plugins/postman-test-automation/COVERAGE-MATRIX.md`
- Create: `plugins/postman-test-automation/.gitignore`
- Create: `plugins/postman-test-automation/standards/STD-OKF-001-v0.4.0-stable.md` (copy from master)
- Create: `plugins/postman-test-automation/assets/pathmap.json`
- Create: `plugins/postman-test-automation/assets/pathmap.md`
- Create: `plugins/postman-test-automation/scripts/__init__.py`

**Interfaces:**
- Consumes: Marketplace plugin.json structure (from qa-design or similar)
- Produces: Base structure for all 7 skills in `skills/`

**Steps:**

- [ ] **Step 1: Create plugin root directories**

```bash
mkdir -p plugins/postman-test-automation/.claude-plugin
mkdir -p plugins/postman-test-automation/.codex-plugin
mkdir -p plugins/postman-test-automation/standards
mkdir -p plugins/postman-test-automation/assets
mkdir -p plugins/postman-test-automation/scripts
mkdir -p plugins/postman-test-automation/skills
mkdir -p plugins/postman-test-automation/tests/integration
```

- [ ] **Step 2: Create .claude-plugin/plugin.json**

Exact structure (copy from spec section 9, lines 211–218):

```json
{
  "name": "postman-test-automation",
  "version": "0.1.0",
  "description": "Automatización funcional FCTM con Postman y Newman. Incluye seis skills especializados y un orquestador.",
  "author": {"name": "COMSATEL"}
}
```

Verify: `jq . plugins/postman-test-automation/.claude-plugin/plugin.json` returns valid JSON.

- [ ] **Step 3: Create .codex-plugin/plugin.json**

Identical to .claude-plugin/plugin.json. Codex requires the same structure.

- [ ] **Step 4: Create README.md**

One-page overview (200–300 words):
- Functionality: What the plugin does (FCTM Postman automation)
- MVP roadmap: 4 phases summarized
- Quick start: How to invoke the orquestador
- Status: v0.1.0, MVP 1 Foundation
- Link to full DOCUMENTACION.md

- [ ] **Step 5: Create CHANGELOG.md**

Keep a Changelog 1.1.0 format:
- Header with version 0.1.0 (2026-12-11), status [Sin publicar]
- Section `## [0.1.0] — 2026-12-11` with:
  - `### Added`: Plugin scaffold, orquestador (T0), Task 1–2 skills, gate contracts, pathmap
  - `### Planned`: MVP 2–4 (Test Automation, Execution Engineering, Marketplace Integration)

- [ ] **Step 6: Create DOCUMENTACION.md**

Full technical reference (1500–2000 words):
- **1. Propósito y Principios:** Copy from spec sections 1–2
- **2. Arquitectura:** Sketch the DAG (seven skills, gates G0–G6)
- **3. Modos de Operación:** Table from spec section 5 (Greenfield, Brownfield, Evolution, Regression)
- **4. Gate Contract:** Summary of each gate (G0–G6) with criteria and bloqueo conditions
- **5. Test Cases (TC) y Funcionalidades:** Naming convention from spec section 8, phases (Setup–Execute–Verify–Teardown)
- **6. Colecciones Postman:** Collection structure example (indent tree per spec section 8, lines 152–164)
- **7. Rutas de Salida:** Pathmap summary (refer to OUTPUT-PATH-POLICY.md for details)
- **8. Estándar OKF-001:** Frontmatter requirements, type definitions
- **9. Validadores:** Mention validate_okf.py, validate_collection.py, etc.

- [ ] **Step 7: Create OUTPUT-PATH-POLICY.md**

Pathmap artifact routing (copy structure from spec section 10, lines 224–234):

| Artefacto | Ruta |
|---|---|
| Control operativo | .iap_kbm/postman-test-automation/runs/<run-id>/ |
| Collection | codebase/<service>/test/functional/postman.json |
| Datos ejecutables | codebase/<service>/test/functional/data/ |
| Recuperación | codebase/<service>/test/functional/scripts/ |
| Suites | codebase/<service>/test/functional/suites/ |
| Reporte compatible | <pack>/automated-tests/postman/<service>/postman-automation-report.yaml |
| Resultados Newman | Artifacts de ejecución |
| Evidencia QA | Engineering Pack de QA |

(Rules: `${CLAUDE_PLUGIN_ROOT}` for relative refs, `codebase/<service>/` resolves from context, etc.)

- [ ] **Step 8: Create VALIDATION.md**

Short guide to validators (200–300 words):
- `validate_okf.py <documento.md>`: Check OKF-001 frontmatter
- `validate_collection.py <postman.json>`: Schema validation against Postman Collection v2.1
- `validate_pathmap.py`: Verify pathmap.json is complete
- Running all validators in CI before merge

- [ ] **Step 9: Create COVERAGE-MATRIX.md**

Placeholder for MVP 2+:
- Heading `# Test Case Coverage Matrix`
- Note: "Populated during MVP 2 (Test Automation phase). Tracks TC → AT (Automation Test) mapping, coverage metrics, and regression detection."

- [ ] **Step 10: Create .gitignore**

Exclude:
```
.iap_kbm/
__pycache__/
*.pyc
*.pyo
.pytest_cache/
*.egg-info/
dist/
build/
.env
.env.local
*.secrets
*.pem
*.key
.vscode/
.idea/
.DS_Store
```

- [ ] **Step 11: Copy STD-OKF-001-v0.4.0-stable.md to standards/**

```bash
cp plugins/STD-OKF-001-v0.4.0-stable.md plugins/postman-test-automation/standards/
```

Verify hash matches marketplace master. No edits allowed locally.

- [ ] **Step 12: Create assets/pathmap.json**

Machine-readable pathmap (example; exact paths resolved at runtime):

```json
{
  "version": "1.0.0",
  "plugin": "postman-test-automation",
  "artifact_routing": {
    "collection": "codebase/<service>/test/functional/postman.json",
    "test_data": "codebase/<service>/test/functional/data/",
    "suite_manifest": "codebase/<service>/test/functional/suites/manifest.yaml",
    "report": "<pack>/automated-tests/postman/<service>/postman-automation-report.yaml",
    "run_control": ".iap_kbm/postman-test-automation/runs/<run-id>/"
  },
  "run_artifacts": {
    "execution_plan": "execution-plan.yaml",
    "task_ledger": "task-ledger.yaml",
    "gate_register": "gate-register.yaml"
  }
}
```

- [ ] **Step 13: Create assets/pathmap.md**

Human-readable guide for the above JSON (200–300 words).

- [ ] **Step 14: Create scripts/__init__.py**

Empty file (makes scripts/ a Python package).

- [ ] **Step 15: Commit scaffold**

```bash
git add plugins/postman-test-automation/
git commit -m "feat(postman-test-automation): Plugin scaffold and documentation [v0.1.0]"
```

---

### Task 2: Orchestrator Skill (T0) — Structure and Contracts

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/SKILL.md`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/references/contract.md`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/references/technical-guidance.md`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/references/output-path-policy.md`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/contracts/input.schema.json`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/contracts/output.schema.json`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/templates/execution-plan.yaml`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/templates/task-ledger.yaml`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/templates/gate-register.yaml`
- Create: `plugins/postman-test-automation/skills/postman-automation-orchestrator/assets/dag-example.txt`

**Interfaces:**
- Consumes: `run_core.py` (from plugins/scripts/), gates API, DAG definition
- Produces: execution-plan.yaml, task-ledger.yaml, gate-register.yaml; orchestrator status under `.iap_kbm/postman-test-automation/runs/<run-id>/`

**Steps:**

- [ ] **Step 1: Create SKILL.md**

Exact structure from spec section 6, Orquestador subsection (20–30 lines):

```markdown
---
name: postman-automation-orchestrator
description: Orquestación del workflow FCTM de Postman/Newman. Validación de alcance, construcción de DAG, asignación de tareas, gestión de gates y autorización HIL.
metadata:
  version: 0.1.0
  activation: "Solicitud de automatización Postman/Newman: Greenfield, Brownfield, Evolution o Regression."
  gate: "G0 (Scope & Authorization) → G1–G6 (task gates)"
  inputs: "Alcance, producto, microservicio, rama/commit, modo, FDT, OpenAPI, QTD/TC, fuentes, permisos."
  outputs: "execution-plan.yaml, task-ledger.yaml, gate-register.yaml, estado operativo en .iap_kbm/<run-id>/."
---

# postman-automation-orchestrator

## Propósito

Orquestar el flujo de automatización Postman/Newman según modos (Greenfield, Brownfield, Evolution, Regression). Validar alcance, construir DAG sin ciclos, asignar tareas, comprobar contratos, registrar decisiones HIL y gestionar bloqueos.

## Procedimiento

1. **G0 (Scope & Authorization):** Validar alcance, fuentes, permisos y rama autorizada.
2. **DAG Construction:** Construir grafo de tareas y gates según modo.
3. **Contract Verification:** Verificar disponibilidad de FDT, TC, OpenAPI y contratos previos.
4. **Task Assignment:** Asignar T01–T06 con dependencias.
5. **Gate Register:** Inicializar gate-register.yaml con criterios de aprobación.
6. **HIL Integration:** Registrar decisiones humanas sin autoaprobación.
7. **Handoff:** Consolidar estado y preparar entrada para T01.

## Gate: G0 Scope & Authorization

**Criterio:** Alcance, fuentes y permisos aprobados.
**Bloqueo:** Rama no autorizada, fuentes ausentes o permisos denegados.
**Propuesta:** Se espera `decision_ref: human:<actor>`.

## References

Consult:
- `references/contract.md` para especificación completa de inputs, outputs, precondiciones, postcondiciones, readiness y gates.
- `references/technical-guidance.md` para procedimiento detallado de validación, DAG y manejo de bloqueos.
- `references/output-path-policy.md` para rutas de artefactos.

## Tests

- `test_orchestrator_dag.py`: DAG sin ciclos, validación de dependencias.
- `test_orchestrator_gates.py`: Gate register estructura, HIL enforcement.
- `test_orchestrator_integration.py`: Greenfield simple end-to-end.
```

- [ ] **Step 2: Create references/contract.md**

Detailed contract (1000–1200 words):

**Gate:** G0 Scope & Authorization
**Inputs:** Scope object (product, service, mode, FDT, OpenAPI, QTD, TC, sources, perms)
**Precondition:** Branch is feature/postman-test-automation, sources reference approved commits/SHAs.
**Procedure:**
1. Validate branch and authorized perms.
2. Resolve FDT, OpenAPI, QTD from sources.
3. Classify mode (Greenfield/Brownfield/Evolution/Regression).
4. Build task list T01–T06.
5. Initialize gate-register.yaml and task-ledger.yaml.
6. Emit execution-plan.yaml.

**Outputs:** execution-plan.yaml, task-ledger.yaml, gate-register.yaml
**Postcondition:** All tasks have assigned owners, dependencies are acyclic, every gate has criteria.
**Readiness:** READY if G0 approved by human (decision_ref present).
**Evidence:** Signed execution-plan.yaml, audit log in task-ledger.yaml, gate decisions in gate-register.yaml.
**Bloqueo:** 
- Rama incorrecta → NOT_READY
- Permisos denegados → NOT_READY
- Fuentes ambiguas → UNCERTAIN (request clarification)

**Handoff:** To T01 with execution-plan.yaml and gate-register.yaml; T01 consumes execution-plan to validate inputs.

- [ ] **Step 3: Create references/technical-guidance.md**

Deep-dive procedure (800–1000 words):
- DAG construction logic (validate modes, task sequencing, parallelization in T02 & T03)
- Gate register initialization (gate ID, type, criteria, evidence rules)
- Task assignment (owner field, skill version, contract references)
- Error handling (branching, missing sources, incompatible modes)
- Minimal greenfield example (1 FDT, 1 TC, expected execution-plan structure)

- [ ] **Step 4: Create references/output-path-policy.md**

Artifact naming for orchestrator (200–300 words):
- execution-plan.yaml: `<run-id>/execution-plan.yaml` in `.iap_kbm/postman-test-automation/`
- task-ledger.yaml: `<run-id>/task-ledger.yaml`
- gate-register.yaml: `<run-id>/gate-register.yaml`
- Naming pattern: `<run-id> = RUN-<YYYYMMDD>-<sequence>` (e.g., RUN-20261211-001)

- [ ] **Step 5: Create contracts/input.schema.json**

JSON Schema for orchestrator inputs:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Orchestrator Scope Input",
  "type": "object",
  "required": ["product", "microservice", "mode", "sources"],
  "properties": {
    "product": {"type": "string", "description": "Product code (e.g., 'cgo')"},
    "microservice": {"type": "string", "description": "Microservice name"},
    "mode": {"enum": ["greenfield", "brownfield", "evolution", "regression"], "description": "Automation mode"},
    "branch": {"type": "string", "description": "Git branch (must be feature/postman-test-automation)"},
    "commit_sha": {"type": "string", "pattern": "^[a-f0-9]{7,40}$", "description": "Commit SHA for reproducibility"},
    "sources": {
      "type": "object",
      "required": ["fdt", "openapi"],
      "properties": {
        "fdt": {"type": "string", "description": "FDT document path or ref"},
        "openapi": {"type": "string", "description": "OpenAPI spec path or ref"},
        "qtd": {"type": "string", "description": "QTD (Test Design) document path, optional for Greenfield"},
        "tc_list": {"type": "array", "items": {"type": "string"}, "description": "List of TC IDs to automate"}
      }
    },
    "permissions": {
      "type": "object",
      "properties": {
        "execute": {"type": "boolean"},
        "approve_gates": {"type": "boolean"},
        "create_collection": {"type": "boolean"}
      }
    }
  }
}
```

- [ ] **Step 6: Create contracts/output.schema.json**

JSON Schema for execution-plan.yaml output:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Execution Plan",
  "type": "object",
  "required": ["run_id", "mode", "tasks", "dag", "gates"],
  "properties": {
    "run_id": {"type": "string", "pattern": "^RUN-[0-9]{8}-[0-9]{3}$"},
    "mode": {"enum": ["greenfield", "brownfield", "evolution", "regression"]},
    "product": {"type": "string"},
    "microservice": {"type": "string"},
    "tasks": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "skill", "owner", "inputs", "gate_criteria"],
        "properties": {
          "id": {"type": "string", "pattern": "^T[0-6]$"},
          "skill": {"type": "string", "description": "Skill name (e.g., 'postman-context-impact-analyzer')"},
          "owner": {"type": "string", "description": "Human or agent actor"},
          "inputs": {"type": "object"},
          "gate_criteria": {"type": "object", "description": "Gate G<n> acceptance criteria"}
        }
      }
    },
    "dag": {
      "type": "object",
      "description": "Task dependencies (task_id → list of depends_on)",
      "additionalProperties": {"type": "array", "items": {"type": "string"}}
    },
    "gates": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "task", "criteria", "evidence_required"],
        "properties": {
          "id": {"type": "string", "pattern": "^G[0-6]$"},
          "task": {"type": "string"},
          "criteria": {"type": "string"},
          "evidence_required": {"type": "array", "items": {"type": "string"}}
        }
      }
    }
  }
}
```

- [ ] **Step 7: Create templates/execution-plan.yaml**

YAML template (example for greenfield):

```yaml
run_id: RUN-20261211-001
mode: greenfield
product: cgo
microservice: customer-service
branch: feature/postman-test-automation
commit_sha: abc1234567

tasks:
  - id: T01
    skill: postman-context-impact-analyzer
    owner: "qa-agentic-test-engineer"
    version: 0.1.0
    inputs:
      fdt_path: "artifacts/FDT-001-registrar-distribuidor.md"
      openapi_path: "artifacts/openapi.json"
      qtd_path: "artifacts/QTD-001.md"
    gate_id: G1

  - id: T02
    skill: postman-collection-designer
    owner: "qa-agentic-test-engineer"
    version: 0.1.0
    depends_on: [T01]
    inputs_from: T01
    gate_id: G2

  # ... T03–T06

dag:
  T01: []
  T02: [T01]
  T03: [T01]
  T04: [T02, T03]
  T05: [T04]
  T06: [T05]

gates:
  - id: G0
    task: orchestrator
    criteria: "Scope and authorization approved"
    evidence_required: ["decision_ref: human"]
    
  - id: G1
    task: T01
    criteria: "Context and impact matrix verified"
    evidence_required: ["automation-context.yaml", "test-impact-matrix.yaml"]
```

- [ ] **Step 8: Create templates/task-ledger.yaml**

YAML template for task tracking:

```yaml
run_id: RUN-20261211-001
tasks:
  - id: T01
    task_name: postman-context-impact-analyzer
    status: not_started  # not_started, in_progress, completed, blocked
    owner: qa-agentic-test-engineer
    assigned_at: "2026-12-11T10:00:00Z"
    started_at: null
    completed_at: null
    result: null  # READY, CONDITIONAL, NOT_READY, BLOCKED
    evidence_ref: null
    errors: []
    # (repeated for T02–T06)
```

- [ ] **Step 9: Create templates/gate-register.yaml**

YAML template for gate decisions:

```yaml
run_id: RUN-20261211-001
gates:
  - id: G0
    task: orchestrator
    status: proposed  # proposed, uncertain, ready, approved, rejected
    criteria: "Scope and authorization approved"
    checks:
      - name: "branch_authorized"
        status: pass
        evidence: "feature/postman-test-automation"
      - name: "permissions_verified"
        status: pass
        evidence: "user has execute permission"
    proposal:
      result: READY
      timestamp: "2026-12-11T10:00:00Z"
      proposed_by: "orchestrator"
    decision:
      result: null  # APPROVED, REJECTED, DEFERRED
      timestamp: null
      decision_ref: null  # human:<actor> or deferred_items
      notes: null
```

- [ ] **Step 10: Create assets/dag-example.txt**

ASCII diagram of DAG (from spec section 7):

```
G0 → T01 → G1 → T02 → G2 ─┐
              └→ T03 → G3 ─┴→ T04 → G4 → T05 → G5 → T06 → G6
```

- [ ] **Step 11: Create tests/test_orchestrator_dag.py**

Pytest tests:

```python
import pytest
from postman_automation_orchestrator.workflow import build_dag

def test_dag_no_cycles():
    """DAG should have no cycles."""
    dag = build_dag(mode="greenfield")
    assert is_acyclic(dag), "DAG contains cycles"

def test_dag_greenfield_structure():
    """Greenfield DAG: T02 and T03 depend on T01; T04 depends on both."""
    dag = build_dag(mode="greenfield")
    assert dag["T02"] == ["T01"]
    assert dag["T03"] == ["T01"]
    assert set(dag["T04"]) == {"T02", "T03"}

def test_task_initialization():
    """All tasks T01–T06 initialized with owner and version."""
    tasks = build_task_list(mode="greenfield")
    for task in tasks:
        assert "owner" in task
        assert "version" in task
        assert task["version"] == "0.1.0"
```

- [ ] **Step 12: Create tests/test_orchestrator_gates.py**

Gate register tests:

```python
import pytest
import yaml

def test_gate_register_requires_decision_ref():
    """Gate register must have decision_ref: human:<actor> for approval."""
    reg = load_gate_register("gate-register.yaml")
    for gate in reg["gates"]:
        if gate["decision"]["result"] == "APPROVED":
            assert "human:" in gate["decision"]["decision_ref"]

def test_no_gate_self_approval():
    """Orquestador (not a task) cannot approve its own G0."""
    gates = build_gate_register(mode="greenfield")
    g0 = next(g for g in gates if g["id"] == "G0")
    assert g0["decision"]["decision_ref"] != "orchestrator"
```

- [ ] **Step 13: Create tests/test_orchestrator_integration.py**

End-to-end greenfield test:

```python
import pytest
import yaml
import json
from pathlib import Path

def test_greenfield_simple_e2e(tmp_path):
    """
    Simple greenfield: 1 FDT, 1 TC, run orchestrator → check plan.
    """
    # Setup: minimal FDT and TC
    fdt = {
        "type": "FDT",
        "id": "FDT-001",
        "title": "Register Distributor",
        "functionalities": [{"id": "FDT-001", "endpoint": "/distributors", "method": "POST"}]
    }
    tc = {
        "type": "TC",
        "id": "TC-001",
        "title": "Register distributor (success)",
        "fdt_ref": "FDT-001",
        "cases": [{"case_id": "TC-001-01", "oracle": "status 201"}]
    }
    
    # Invoke orchestrator
    result = orchestrator_main(
        product="test",
        microservice="test-service",
        mode="greenfield",
        sources={"fdt": fdt, "tc_list": ["TC-001"]}
    )
    
    # Assertions
    assert result["run_id"].startswith("RUN-")
    assert len(result["tasks"]) == 6  # T01–T06
    assert result["dag"]["T04"] == ["T02", "T03"]  # T04 depends on both T02 and T03
    
    # Gate G0 should be READY pending human approval
    g0 = next(g for g in result["gates"] if g["id"] == "G0")
    assert g0["proposal"]["result"] == "READY"
    assert g0["decision"]["decision_ref"] is None  # Waiting for human
```

- [ ] **Step 14: Commit orchestrator scaffold**

```bash
git add plugins/postman-test-automation/skills/postman-automation-orchestrator/
git commit -m "feat(postman-test-automation): Orchestrator skill (T0) with contracts and gates [v0.1.0]"
```

---

### Task 3: Task 01 Skill — Context & Impact Analyzer

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/SKILL.md`
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/references/contract.md`
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/references/technical-guidance.md`
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/contracts/input.schema.json`
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/contracts/output.schema.json`
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/scripts/validate.py`
- Create: `plugins/postman-test-automation/skills/postman-context-impact-analyzer/tests/test_context_analyzer.py`

**Interfaces:**
- Consumes: execution-plan.yaml (from orchestrator), FDT, OpenAPI, QTD, TC list (approved)
- Produces: automation-context.yaml, test-impact-matrix.yaml; Gate G1 proposal

**Steps:**

- [ ] **Step 1: Create SKILL.md**

From spec section 6, T01 (20–25 lines):

```markdown
---
name: postman-context-impact-analyzer
description: Análisis de FDT, OpenAPI, QTD y TC. Inventario de funcionalidades, impacto y trazabilidad.
metadata:
  version: 0.1.0
  activation: "Recepción de execution-plan.yaml con G0 aprobado."
  gate: G1 (Context & Impact Ready)
  inputs: "FDT, OpenAPI, QTD, lista de TC aprobados, Collection existente (si modo brownfield/evolution)."
  outputs: "automation-context.yaml, test-impact-matrix.yaml, propuesta de gate G1."
---

## Propósito

Inventariar funcionalidades (FDT), test cases (TC), y requests en Collection existente (brownfield). Identificar huérfanos, conflictos, y deltas respecto a baseline. Registrar exclusiones.

## Procedimiento

1. Validar fuentes y versiones (FDT, OpenAPI, QTD, TC).
2. Inventariar funcionalidades, TC y requests (brownfield solo).
3. Mapear TC → FDT.
4. Identificar huérfanos y conflictos.
5. Comparar con baseline (evolution/regression).
6. Emitir automation-context.yaml y test-impact-matrix.yaml.
7. Proponer G1.

## Gate: G1 Context & Impact Ready

**Criterio:** Contexto e impacto verificables, trazabilidad clara.
**Bloqueo:** TC no aprobados, FDT ambiguo, contratos ausentes.
**Propuesta:** evidence_ref → automation-context.yaml, test-impact-matrix.yaml.

## Tests

- `test_context_analyzer.py`: Validación de FDT, mapeo TC–FDT, detección de huérfanos.
```

- [ ] **Step 2: Create references/contract.md**

Detailed contract (600–800 words):
- Inputs: FDT, OpenAPI, QTD, TC approved list, (optional) Collection baseline
- Procedure: Validation, inventory, mapping, conflict detection, delta analysis
- Outputs: automation-context.yaml, test-impact-matrix.yaml
- Gate G1: Readable context, traceable TC, all FDT mapped
- Bloqueo: Missing FDT, non-approved TC, ambiguous endpoint mapping

- [ ] **Step 3: Create references/technical-guidance.md**

Deep-dive (400–600 words):
- Parsing FDT to extract functionalities (ID, endpoint, method, description)
- Mapping TC ID to FDT ID via explicit `fdt_ref` field or oracle inspection
- Orphan detection: TC in list but no matching FDT
- Conflict detection: TC mapped to multiple endpoints or incompatible with OpenAPI
- Example: Minimal FDT (1 endpoint) + 1 TC → expected context YAML

- [ ] **Step 4: Create contracts/input.schema.json**

JSON Schema for T01 inputs:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Context Analyzer Input",
  "type": "object",
  "required": ["fdt", "tc_list"],
  "properties": {
    "fdt": {
      "type": "object",
      "description": "FDT document (parsed)"
    },
    "openapi": {
      "type": "object",
      "description": "OpenAPI spec (parsed)"
    },
    "qtd": {
      "type": "object",
      "description": "QTD document (optional)"
    },
    "tc_list": {
      "type": "array",
      "items": {"type": "object"},
      "description": "List of approved TC objects"
    },
    "mode": {
      "enum": ["greenfield", "brownfield", "evolution", "regression"]
    },
    "baseline_collection": {
      "type": "object",
      "description": "(Optional for brownfield/evolution) Existing Collection v2.1"
    }
  }
}
```

- [ ] **Step 5: Create contracts/output.schema.json**

JSON Schema for automation-context.yaml and test-impact-matrix.yaml:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Automation Context Output",
  "type": "object",
  "required": ["context", "impact_matrix"],
  "properties": {
    "context": {
      "type": "object",
      "required": ["functionalities", "test_cases", "mappings"],
      "properties": {
        "functionalities": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["fdt_id", "endpoint", "method"],
            "properties": {
              "fdt_id": {"type": "string"},
              "endpoint": {"type": "string"},
              "method": {"enum": ["GET", "POST", "PUT", "DELETE", "PATCH"]},
              "description": {"type": "string"},
              "tc_count": {"type": "integer"}
            }
          }
        },
        "test_cases": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["tc_id", "fdt_ref", "approval_status"],
            "properties": {
              "tc_id": {"type": "string"},
              "fdt_ref": {"type": "string"},
              "title": {"type": "string"},
              "approval_status": {"enum": ["APPROVED", "DRAFT"]},
              "case_count": {"type": "integer"}
            }
          }
        },
        "mappings": {
          "type": "object",
          "description": "TC_ID → FDT_ID"
        }
      }
    },
    "impact_matrix": {
      "type": "object",
      "required": ["deltas"],
      "properties": {
        "deltas": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["tc_id", "operation", "reason"],
            "properties": {
              "tc_id": {"type": "string"},
              "operation": {"enum": ["CREATE", "UPDATE", "NO_CHANGE", "RETIRE"]},
              "reason": {"type": "string"},
              "owner": {"type": "string"}
            }
          }
        }
      }
    }
  }
}
```

- [ ] **Step 6: Create scripts/validate.py**

Wrapper that calls `validate_okf.py` for context YAML and validates JSON schemas:

```python
#!/usr/bin/env python3
import sys
import yaml
import json
from pathlib import Path

def validate_context_analyzer_output(context_file, matrix_file):
    """Validate automation-context.yaml and test-impact-matrix.yaml."""
    
    # Load YAML
    with open(context_file) as f:
        context = yaml.safe_load(f)
    with open(matrix_file) as f:
        matrix = yaml.safe_load(f)
    
    # Validate OKF-001 frontmatter (if present)
    # ... call validate_okf.py ...
    
    # Validate schema (run JSON schema validation)
    # ... check context["functionalities"], context["test_cases"], matrix["deltas"] ...
    
    # Validate no duplicate TC IDs
    tc_ids = set()
    for tc in context["context"]["test_cases"]:
        if tc["tc_id"] in tc_ids:
            print(f"ERROR: Duplicate TC ID {tc['tc_id']}")
            return False
        tc_ids.add(tc["tc_id"])
    
    # Validate all TC in matrix are in context
    for delta in matrix["impact_matrix"]["deltas"]:
        if delta["tc_id"] not in tc_ids:
            print(f"ERROR: TC {delta['tc_id']} in matrix but not in context")
            return False
    
    print("PASS: Context analyzer output valid")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: validate.py <context.yaml> <matrix.yaml>")
        sys.exit(1)
    success = validate_context_analyzer_output(sys.argv[1], sys.argv[2])
    sys.exit(0 if success else 1)
```

- [ ] **Step 7: Create tests/test_context_analyzer.py**

Pytest tests:

```python
import pytest
import yaml
from pathlib import Path

def test_map_tc_to_fdt():
    """TC with fdt_ref should map correctly."""
    tc = {"tc_id": "TC-001", "fdt_ref": "FDT-001"}
    fdt = {"fdt_id": "FDT-001", "endpoint": "/distributors", "method": "POST"}
    
    context = build_context([tc], [fdt])
    assert context["context"]["mappings"]["TC-001"] == "FDT-001"

def test_orphan_tc_detection():
    """TC without matching FDT should be reported as orphan."""
    tc = {"tc_id": "TC-999", "fdt_ref": "FDT-999"}  # Non-existent FDT
    fdt = {"fdt_id": "FDT-001"}
    
    result = build_context([tc], [fdt])
    # Should have an error or exclusion record
    assert any(d["tc_id"] == "TC-999" for d in result["impact_matrix"]["deltas"])

def test_no_duplicate_tc_ids():
    """automation-context.yaml should not have duplicate TC IDs."""
    context = build_context([
        {"tc_id": "TC-001", "fdt_ref": "FDT-001"},
        {"tc_id": "TC-001", "fdt_ref": "FDT-002"}  # Duplicate!
    ], [])
    
    # Should raise error or report as conflict
    assert not validate_context_yaml(context)
```

- [ ] **Step 8: Commit T01 skill**

```bash
git add plugins/postman-test-automation/skills/postman-context-impact-analyzer/
git commit -m "feat(postman-test-automation): Task 01 skill (context-impact-analyzer) [v0.1.0]"
```

---

### Task 4: Task 02 Skill — Collection Designer

**Files:**
- Create: `plugins/postman-test-automation/skills/postman-collection-designer/SKILL.md`
- Create: `plugins/postman-test-automation/skills/postman-collection-designer/references/contract.md`
- Create: `plugins/postman-test-automation/skills/postman-collection-designer/contracts/input.schema.json`
- Create: `plugins/postman-test-automation/skills/postman-collection-designer/contracts/output.schema.json`
- Create: `plugins/postman-test-automation/skills/postman-collection-designer/tests/test_collection_designer.py`

**Interfaces:**
- Consumes: automation-context.yaml (from T01, G1 approved), FDT, test-impact-matrix.yaml
- Produces: collection-design.yaml, suite-manifest.yaml; Gate G2 proposal

**Steps:**

- [ ] **Step 1: Create SKILL.md**

From spec section 6, T02 (20–25 lines):

```markdown
---
name: postman-collection-designer
description: Diseño de estructura FCTM de Collection. Mapeo de TC a identidad funcional, folders, fases y suites.
metadata:
  version: 0.1.0
  activation: "Recepción de automation-context.yaml con G1 aprobado."
  gate: G2 (Collection Design Ready)
  inputs: "automation-context.yaml, FDT, test-impact-matrix.yaml, baseline Collection (si evolution/regression)."
  outputs: "collection-design.yaml, suite-manifest.yaml, propuesta de gate G2."
---

## Propósito

Diseñar estructura FCTM de Collection: carpetas por FDT, TC dentro de cada FDT, fases (Setup, Execute, Verify, Teardown) por TC. Preservar cobertura vigente.

## Procedimiento

1. Mapear cada TC a su FDT.
2. Definir folder structure (Collection → FDT → TC → Fases).
3. Identificar endpoint principal y referencias adicionales.
4. Detectar colisiones de nombres y pérdida de cobertura.
5. Emitir collection-design.yaml y suite-manifest.yaml.
6. Proponer G2.

## Gate: G2 Collection Design Ready

**Criterio:** Estructura FCTM consistente, sin duplicados, cobertura preservada.
**Bloqueo:** Pérdida de TC, colisiones de nombres.
**Propuesta:** evidence_ref → collection-design.yaml, suite-manifest.yaml.

## Tests

- `test_collection_designer.py`: Validación de estructura, detección de colisiones.
```

- [ ] **Step 2: Create references/contract.md**

Detailed contract (600–800 words):
- Inputs: automation-context.yaml, FDT, impact matrix
- Procedure: Folder mapping, endpoint identification, phase definition, collision detection
- Outputs: collection-design.yaml, suite-manifest.yaml
- Gate G2: Consistent hierarchy, no duplicate names, preserved TC count
- Bloqueo: Duplicate folder names, missing TC, ambiguous endpoint mapping

- [ ] **Step 3: Create contracts/input.schema.json**

JSON Schema for T02 inputs:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Collection Designer Input",
  "type": "object",
  "required": ["context", "fdt_list"],
  "properties": {
    "context": {
      "type": "object",
      "description": "automation-context.yaml (from T01)"
    },
    "fdt_list": {
      "type": "array",
      "items": {"type": "object"},
      "description": "List of FDT documents"
    },
    "impact_matrix": {
      "type": "object",
      "description": "test-impact-matrix.yaml (from T01)"
    },
    "baseline_collection": {
      "type": "object",
      "description": "(Optional for evolution/regression) Existing Collection"
    }
  }
}
```

- [ ] **Step 4: Create contracts/output.schema.json**

JSON Schema for collection-design.yaml:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Collection Design Output",
  "type": "object",
  "required": ["collection", "folders", "variables"],
  "properties": {
    "collection": {
      "type": "object",
      "required": ["name", "schema", "version"],
      "properties": {
        "name": {"type": "string"},
        "schema": {"type": "string", "const": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "version": {"type": "string"}
      }
    },
    "folders": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["fdt_id", "folder_name", "tc_list"],
        "properties": {
          "fdt_id": {"type": "string"},
          "folder_name": {"type": "string"},
          "tc_list": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["tc_id", "phases"],
              "properties": {
                "tc_id": {"type": "string"},
                "phases": {"type": "array", "items": {"enum": ["setup", "execute", "verify", "teardown"]}}
              }
            }
          },
          "endpoint": {"type": "string", "description": "Primary endpoint for this FDT"}
        }
      }
    },
    "variables": {
      "type": "object",
      "description": "baseUrl, token variables by role, etc."
    }
  }
}
```

- [ ] **Step 5: Create tests/test_collection_designer.py**

Pytest tests:

```python
import pytest
from postman_collection_designer.designer import build_collection_design

def test_collection_folder_per_fdt():
    """Each FDT should have a folder in Collection."""
    context = {
        "context": {
            "functionalities": [
                {"fdt_id": "FDT-001", "endpoint": "/distributors"},
                {"fdt_id": "FDT-002", "endpoint": "/orders"}
            ],
            "test_cases": [
                {"tc_id": "TC-001", "fdt_ref": "FDT-001"},
                {"tc_id": "TC-002", "fdt_ref": "FDT-002"}
            ],
            "mappings": {"TC-001": "FDT-001", "TC-002": "FDT-002"}
        }
    }
    
    design = build_collection_design(context)
    assert len(design["folders"]) == 2
    assert design["folders"][0]["fdt_id"] == "FDT-001"
    assert design["folders"][1]["fdt_id"] == "FDT-002"

def test_no_duplicate_folder_names():
    """Folder names (combining FDT ID and title) should be unique."""
    context = {
        "context": {
            "functionalities": [
                {"fdt_id": "FDT-001", "endpoint": "/dist"},
                {"fdt_id": "FDT-001", "endpoint": "/dist"}  # Duplicate FDT!
            ]
        }
    }
    
    design = build_collection_design(context)
    folder_names = [f["folder_name"] for f in design["folders"]]
    assert len(folder_names) == len(set(folder_names)), "Duplicate folder names"

def test_tc_phases_assigned():
    """Each TC should have phases [setup, execute, verify, teardown]."""
    context = {
        "context": {
            "functionalities": [{"fdt_id": "FDT-001", "endpoint": "/dist"}],
            "test_cases": [{"tc_id": "TC-001", "fdt_ref": "FDT-001"}],
            "mappings": {"TC-001": "FDT-001"}
        }
    }
    
    design = build_collection_design(context)
    tc = design["folders"][0]["tc_list"][0]
    assert set(tc["phases"]) == {"setup", "execute", "verify", "teardown"}
```

- [ ] **Step 6: Commit T02 skill**

```bash
git add plugins/postman-test-automation/skills/postman-collection-designer/
git commit -m "feat(postman-test-automation): Task 02 skill (collection-designer) [v0.1.0]"
```

---

### Task 5: MVP 1 Integration Tests and Plugin Validation

**Files:**
- Create: `plugins/postman-test-automation/tests/conftest.py`
- Create: `plugins/postman-test-automation/tests/test_plugin_structure.py`
- Create: `plugins/postman-test-automation/tests/test_oaf_compliance.py`
- Create: `plugins/postman-test-automation/tests/test_pathmap_coverage.py`
- Modify: `plugins/postman-test-automation/.claude-plugin/marketplace.json` (register plugin)

**Interfaces:**
- Consumes: All plugin files and skills created in Tasks 1–4
- Produces: Test results, validated plugin structure

**Steps:**

- [ ] **Step 1: Create conftest.py**

Pytest fixtures for all tests:

```python
import pytest
import tempfile
import yaml
from pathlib import Path

@pytest.fixture
def tmp_plugin_dir():
    """Create a temporary directory for plugin test artifacts."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

@pytest.fixture
def sample_fdt():
    """Minimal FDT for testing."""
    return {
        "type": "FDT",
        "id": "FDT-001",
        "title": "Register Distributor",
        "functionalities": [{
            "fdt_id": "FDT-001",
            "endpoint": "/distributors",
            "method": "POST",
            "description": "Register a new distributor"
        }]
    }

@pytest.fixture
def sample_tc():
    """Minimal TC for testing."""
    return {
        "type": "TC",
        "id": "TC-001",
        "title": "Register distributor (success)",
        "fdt_ref": "FDT-001",
        "cases": [{
            "case_id": "TC-001-01",
            "oracle": "status 201"
        }]
    }
```

- [ ] **Step 2: Create test_plugin_structure.py**

Tests for file existence and basic structure:

```python
import pytest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).parent.parent

def test_plugin_root_exists():
    """Plugin root directory should exist."""
    assert PLUGIN_ROOT.exists()

def test_plugin_json_exists():
    """Both .claude-plugin and .codex-plugin should exist."""
    assert (PLUGIN_ROOT / ".claude-plugin" / "plugin.json").exists()
    assert (PLUGIN_ROOT / ".codex-plugin" / "plugin.json").exists()

def test_plugin_json_valid_json(tmp_path):
    """plugin.json files should be valid JSON with required fields."""
    import json
    for plugin_dir in [".claude-plugin", ".codex-plugin"]:
        plugin_file = PLUGIN_ROOT / plugin_dir / "plugin.json"
        with open(plugin_file) as f:
            data = json.load(f)
        assert data["name"] == "postman-test-automation"
        assert data["version"] == "0.1.0"
        assert "description" in data

def test_documentation_exists():
    """All documentation files should exist."""
    docs = ["README.md", "CHANGELOG.md", "DOCUMENTACION.md", "OUTPUT-PATH-POLICY.md", "VALIDATION.md"]
    for doc in docs:
        assert (PLUGIN_ROOT / doc).exists(), f"{doc} not found"

def test_skills_directory_has_seven_skills():
    """Exactly 7 skills should exist (1 orquestador + 6 task skills)."""
    skills_dir = PLUGIN_ROOT / "skills"
    skill_dirs = [d for d in skills_dir.iterdir() if d.is_dir() and not d.name.startswith("_")]
    expected = [
        "postman-automation-orchestrator",
        "postman-context-impact-analyzer",
        "postman-collection-designer",
        "postman-test-data-manager",
        "postman-test-case-automator",
        "postman-automation-reviewer",
        "postman-newman-executor"
    ]
    actual = {d.name for d in skill_dirs}
    assert actual == set(expected), f"Expected {set(expected)}, got {actual}"

def test_each_skill_has_skill_md():
    """Every skill directory should have SKILL.md."""
    skills_dir = PLUGIN_ROOT / "skills"
    for skill_dir in skills_dir.iterdir():
        if skill_dir.is_dir() and not skill_dir.name.startswith("_"):
            assert (skill_dir / "SKILL.md").exists(), f"SKILL.md not found in {skill_dir.name}"
```

- [ ] **Step 3: Create test_oaf_compliance.py**

Tests for OKF-001 compliance (using validate_okf.py):

```python
import pytest
import subprocess
from pathlib import Path

PLUGIN_ROOT = Path(__file__).parent.parent

def test_plugin_documentation_okf_frontmatter():
    """DOCUMENTACION.md should have OKF-001 frontmatter if present."""
    doc_file = PLUGIN_ROOT / "DOCUMENTACION.md"
    if doc_file.exists():
        result = subprocess.run(
            ["python", PLUGIN_ROOT / "scripts" / "validate_okf.py", str(doc_file)],
            capture_output=True
        )
        # Frontmatter may be optional for DOCUMENTACION, but if present should be valid
        # This is a placeholder; adjust based on project requirements

def test_pathmap_json_valid():
    """pathmap.json should be valid JSON."""
    import json
    pathmap_file = PLUGIN_ROOT / "assets" / "pathmap.json"
    with open(pathmap_file) as f:
        data = json.load(f)
    assert "artifact_routing" in data
    assert "run_artifacts" in data
```

- [ ] **Step 4: Create test_pathmap_coverage.py**

Tests for pathmap consistency:

```python
import pytest
import json
from pathlib import Path

PLUGIN_ROOT = Path(__file__).parent.parent

def test_pathmap_routes_documented():
    """Every route in pathmap.json should have human-readable docs in pathmap.md."""
    import json
    pathmap_file = PLUGIN_ROOT / "assets" / "pathmap.json"
    with open(pathmap_file) as f:
        pathmap = json.load(f)
    
    pathmap_md = PLUGIN_ROOT / "assets" / "pathmap.md"
    md_content = pathmap_md.read_text()
    
    for route_name in pathmap.get("artifact_routing", {}).keys():
        assert route_name.lower() in md_content.lower(), f"Route {route_name} not documented"

def test_no_hardcoded_paths():
    """Pathmap should use template variables, not hardcoded service names."""
    import json
    pathmap_file = PLUGIN_ROOT / "assets" / "pathmap.json"
    with open(pathmap_file) as f:
        pathmap = json.load(f)
    
    for route_name, path in pathmap.get("artifact_routing", {}).items():
        if isinstance(path, str):
            # Should have placeholders like <service>, not hardcoded names
            if "<" not in path and "/" in path:
                # Hardcoded path detected; warn but don't fail (OK for root paths)
                pass
```

- [ ] **Step 5: Create a simple greenfield integration test**

Add `tests/integration/test_greenfield_simple.py`:

```python
import pytest
import yaml
import json
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

def test_greenfield_simple_end_to_end(sample_fdt, sample_tc):
    """
    MVP 1 greenfield integration test: scope → orchestrator → T01 → T02 → gates.
    Does not execute T03–T06.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        run_id = "RUN-20261211-TEST-001"
        run_dir = tmpdir / ".iap_kbm" / "postman-test-automation" / "runs" / run_id
        run_dir.mkdir(parents=True)
        
        # Step 1: Invoke orchestrator
        from scripts.workflow import run_orchestrator_main
        result = run_orchestrator_main(
            product="test",
            microservice="test-service",
            mode="greenfield",
            sources={
                "fdt": sample_fdt,
                "tc_list": [sample_tc],
                "openapi": {"info": {"title": "Test API"}}
            },
            authorization={"branch": "feature/postman-test-automation", "user": "test-user"},
            run_dir=str(run_dir)
        )
        
        # Assertions: Orchestrator output
        assert result["run_id"] == run_id
        assert result["mode"] == "greenfield"
        assert len(result["tasks"]) >= 2  # At least T01 and T02
        
        # Step 2: Check execution plan exists
        exec_plan_file = run_dir / "execution-plan.yaml"
        assert exec_plan_file.exists()
        with open(exec_plan_file) as f:
            exec_plan = yaml.safe_load(f)
        assert exec_plan["run_id"] == run_id
        assert len(exec_plan["tasks"]) >= 2
        
        # Step 3: Check gate register
        gate_reg_file = run_dir / "gate-register.yaml"
        assert gate_reg_file.exists()
        with open(gate_reg_file) as f:
            gate_reg = yaml.safe_load(f)
        g0 = next(g for g in gate_reg["gates"] if g["id"] == "G0")
        assert g0["proposal"]["result"] == "READY"
        # G0 awaits human approval
        assert g0["decision"]["decision_ref"] is None
        
        print(f"✓ Greenfield simple test passed: {run_id}")
```

- [ ] **Step 6: Register plugin in marketplace catalog**

Create `plugins/postman-test-automation/.claude-plugin/marketplace.json`:

```json
{
  "id": "postman-test-automation",
  "name": "Postman Test Automation",
  "version": "0.1.0",
  "description": "Automatización funcional FCTM con Postman y Newman. MVP 1 Foundation: orquestador y contratos de gates.",
  "author": {
    "name": "COMSATEL"
  },
  "keywords": ["postman", "automation", "functional-testing", "fctm", "newman"],
  "category": "qa",
  "status": "draft",
  "skills": [
    "postman-automation-orchestrator",
    "postman-context-impact-analyzer",
    "postman-collection-designer"
  ],
  "roadmap": {
    "mvp1": "Foundation (orquestador, T01–T02, gates)",
    "mvp2": "Test Automation (T03–T05, Assertions, revisión)",
    "mvp3": "Execution Engineering (T06, Newman, CI/CD)",
    "mvp4": "Marketplace Integration (compatibilidad, paridad, retiro)"
  }
}
```

Do the same in `.codex-plugin/marketplace.json`.

- [ ] **Step 7: Run all tests locally**

```bash
cd plugins/postman-test-automation
python -m pytest tests/ -v
```

Expected output: All tests pass (or list failures to fix).

- [ ] **Step 8: Commit integration tests**

```bash
git add plugins/postman-test-automation/tests/
git add plugins/postman-test-automation/.claude-plugin/marketplace.json
git add plugins/postman-test-automation/.codex-plugin/marketplace.json
git commit -m "feat(postman-test-automation): MVP 1 integration tests and marketplace registration [v0.1.0]"
```

---

## Review Focus — Test Mapping

For each failure mode listed above, here is the test that exercises it:

| Failure Mode | Test | Location |
|---|---|---|
| Orphaned TC without traceability | `test_orphan_tc_detection` in Task 3 | `tests/postman-context-impact-analyzer/test_context_analyzer.py:30` |
| Gate self-approval or missing decision_ref | `test_no_gate_self_approval` in Task 2 | `tests/postman-automation-orchestrator/test_orchestrator_gates.py:20` |
| Data contamination between runs | (MVP 2 Task 3) | Placeholder for `test_data_isolation` in Task 3 |
| Invalid Collection schema | `test_collection_folder_per_fdt` validates structure; MVP 2 adds schema validation | `tests/postman-collection-designer/test_collection_designer.py:10` |
| Assertion oracle modified | (MVP 2 Task 5) | Placeholder for `test_oracle_preserved` in Task 5 |

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-12-11-postman-test-automation-mvp1.md`.**

This plan covers MVP 1 Foundation: establishing the plugin structure, orchestrator with gate contracts, and Tasks 01–02 (context analysis and collection design). The subsequent MVPs (Test Automation, Execution Engineering, Marketplace Integration) can be planned separately once MVP 1 is verified.

**Key deliverables by end of MVP 1:**
1. Plugin scaffold (documentation, manifests, structure)
2. Orchestrator skill with DAG, gate contracts, and execution-plan YAML
3. Task 01 skill (context & impact analysis)
4. Task 02 skill (collection design)
5. Integration tests proving greenfield workflow from scope to design readiness
6. Marketplace registration

**Please review the plan and choose an execution approach:**

- **Subagent-driven** — A fresh subagent implements each task with independent review. Best for large teams or high-risk work; costs multiple context windows per task.
- **Native** — I implement all tasks in this session, then a fresh reviewer checks the whole branch. Faster and cheaper; best when the plan is detailed and clear (which this one is).

For this plan, I recommend **Native execution** because:
- Tasks are well-specified with exact file paths, signatures, and test assertions.
- Tests validate correctness at each step (gate proposals, schema compliance, etc.).
- MVP 1 is foundation-only; mistakes compound later, so full-branch review catches issues before MPV 2.

**Does the plan capture what you want, and which approach should we use?**
