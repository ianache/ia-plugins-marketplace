---
name: infrastructure-orchestrator
description: Entry point for infrastructure architecture work. Use when the user asks to design, assess, review, migrate or evolve infrastructure (cloud, on-premise or hybrid, covering topology, networking, Kubernetes, security, observability, DR, IaC and CI/CD, costs) for a greenfield, brownfield or evolution initiative. Plans the workflow, dispatches the six specialist skills, validates results, enforces human gates and recovers.
metadata:
  version: "0.3.0"
---
# infrastructure-orchestrator

## Required workflow
1. Read `resources/input-contract.yaml`, `resources/output-contract.yaml`, `resources/gate-checklist.md` and the corporate standard reference.
2. Verify mode, task ID, execution ID, input artifact IDs, source provenance and baseline requirements.
3. Use the matching Markdown template in `templates/`; do not invent missing evidence, approvals or source data.
4. Run `scripts/validate.py` against rendered outputs; verify content and source traceability.
5. Return `templates/task-result.yaml` filled with artifact paths, evidence and errors.
6. Never edit the orchestrator Execution Plan, except the orchestrator itself.

## Modes
- Greenfield: new target design from requirements.
- Brownfield: reconstruct existing as-is and assess evidence confidence.
- Evolution: validate approved baseline, assess delta, design to-be and rollback.

## Capabilities
Workflow ownership, planning, dispatch, validation, gating and recovery

## Output templates
- `templates/execution-plan-okf.md`
- `templates/execution-log-okf.md`
- `templates/gate-register-okf.md`

## Storage layout (mandatory)
Every file the orchestrator owns lives under the base path `.iap_kbm/` (the `orchestrator_root` field of `assets/pathmap.json`), per STD-OKF-001 ("Ubicación y relación con el orchestrator"):

```
.iap_kbm/infra-architecture-design/runs/<run-id>/
    plan.json                    # authoritative plan (only workflow.py writes it)
    plan.json.events.jsonl       # event log
    task-results/                # task-result.yaml returned by each specialist
    execution-plan/  execution-log/  gate-register/   # rendered OKF documents
```

The plan, state, gates and operational evidence are not OKF conceptual documents and are never written under `knowledge/`. The CLI refuses plans outside this layout and task results outside the run folder. Specialist deliverables (topology, requirements, ADRs, ...) keep the paths of each skill's `assets/pathmap.json` and are published to the KB by Merge Request.

When dispatching a specialist, tell it to write its `task-result.yaml` to `<run>\task-results\<task_id>.task-result.yaml`.

## Plan engine
All plan mutations go through `scripts/workflow.py` (needs PyYAML). Use `--run-id` (and `--root` when the project root is not the current directory); `--plan` is accepted only for a path inside the layout above. The task graph per mode and the named gates live in `assets/dependency-map.yaml`; transitions live in `resources/state-machine.yaml`.

```
python scripts/workflow.py create --run-id <run-id> --mode greenfield|brownfield|evolution
python scripts/workflow.py status --run-id <run-id>
python scripts/workflow.py refresh --run-id <run-id>        # PENDING -> READY when dependencies are COMPLETED and required gates APPROVED
python scripts/workflow.py ready --run-id <run-id>          # tasks to dispatch
python scripts/workflow.py update --run-id <run-id> --task T1_assessment --to IN_PROGRESS --execution-id <id>
python scripts/workflow.py submit-result --run-id <run-id> --result <task-result.yaml>   # specialist result: IN_REVIEW | BLOCKED | FAILED
python scripts/workflow.py update --run-id <run-id> --task T1_assessment --to COMPLETED --execution-id <id> --use-submitted
python scripts/workflow.py approve-gate --run-id <run-id> --gate G1_BASELINE_APPROVED --actor human:<id> --evidence <ref>
```

Rules: a gate can only be approved by `human:<id>` after every task in its `after` list is COMPLETED; a task cannot become READY until its dependencies are COMPLETED and its `requires_gates` are APPROVED; a specialist never reports COMPLETED.

## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere aprobación de arquitectura upstream (p.ej., architecture-design) sin `status: stable`, propagar `x-condition: waived-upstream` a todos los documentos OKF generados y bloquear su promoción a `stable` hasta que las dependencias se cierren. Registrar en `ledger.yaml` la decisión y justificación.

## Promoción a `stable` y reapertura

- Al ejecutar `approve-gate` con un actor `human:<id>`, el script pone `status: stable` en el frontmatter de los artefactos que cubre el gate, deja `x-condition` en `null` (si la clave existía) y registra los archivos y su hash en el registro del gate (`artifacts`). Solo cambia esas líneas del frontmatter; no toca el cuerpo ni escribe `verified`.
- Las skills especialistas dejan sus artefactos en `draft`: nunca asignan `stable`.
- `reopen-gate` (solo `human:`, con motivo) anula la aprobación: los artefactos del gate vuelven a `draft` y los gates posteriores ya aprobados quedan `at_risk` como señal. `accept-risk` (solo `human:`) registra que se acepta ese riesgo sin reabrirlos.
- Este plugin no tiene `reopen-task`: reabrir un gate es la forma de rehacer su trabajo (el estado `COMPLETED` es terminal).
- Un artefacto aprobado que se edita después de la aprobación vuelve a `draft` y reabre su gate; el script lo detecta por hash en el siguiente comando.
- `approve-gate` no autentica identidad: registra la declaración `human:` recibida. Ver `STD-OKF-001-v0.4.0-stable.md` y `scripts/workflow.py <comando> --help`.
- Gates aprobados antes de esta regla no tienen `artifacts` en su registro y sus documentos siguen en `draft`: para promoverlos, un humano ejecuta `reopen-gate` y luego `approve-gate` con su propio actor `human:<id>` (los gates posteriores quedan `at_risk` y se resuelven con `accept-risk`). Ningún agente promueve sin esa decisión.
