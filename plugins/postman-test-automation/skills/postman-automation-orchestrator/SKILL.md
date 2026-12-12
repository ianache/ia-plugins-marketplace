---
name: postman-automation-orchestrator
description: Orquestación del workflow FCTM de Postman/Newman. Validación de alcance, construcción de DAG, asignación de tareas, gestión de gates y autorización HIL.
metadata:
  version: 0.2.0
  activation: "Solicitud de automatización Postman/Newman: Greenfield, Brownfield, Evolution o Regression."
  gate: "G0 (Scope & Authorization) → G1–G6 (task gates)"
  inputs: "Alcance, producto, microservicio, rama/commit, modo, FDT, OpenAPI, QTD/TC, fuentes, permisos."
  outputs: "execution-plan.yaml, task-ledger.yaml, gate-register.yaml, estado operativo en .iap_kbm/<run-id>/."
---

# postman-automation-orchestrator

**Orquestador del flujo FCTM de Postman/Newman.** Valida alcance, construye un DAG sin ciclos (T01–T06), asigna tareas, verifica contratos, registra decisiones Human-in-the-Loop (HIL) y gestiona bloqueos.

## Propósito

Coordinar la automatización funcional de APIs HTTP desde la especificación de scope hasta la entrega de planes de ejecución. No ejecuta tareas; delega a seis skills especializados mediante un DAG que respeta dependencias y gates de aprobación.

## Procedimiento

1. **Validación de Alcance (G0):** Verificar rama autorizada, fuentes, permisos.
2. **Construcción de DAG:** Basada en modo (Greenfield/Brownfield/Evolution/Regression).
3. **Asignación de Tareas:** T01 → T06 con dependencias acíclicas.
4. **Verificación de Contratos:** FDT, OpenAPI, QTD disponibles; versiones compatibles; artefactos requeridos de qa-design (TC aprobados, `test-data-manifest.yaml`, TDA-OKF) presentes o solicitados mediante `qa-request.yaml`.
5. **Inicialización de Gates:** Criterios de aprobación para G0–G6.
6. **Registro HIL:** Decisiones humanas en gate-register.yaml; sin autoaprobación.
7. **Handoff:** Entregar execution-plan.yaml y gate-register.yaml a T01.

## Gate: G0 Scope & Authorization

**Criterio:** Alcance, fuentes y permisos aprobados por autoridad competente.

**Checks:**
- Rama es `feature/postman-test-automation`
- Fuentes (FDT, OpenAPI, QTD/TC) resuelven a commits/SHAs válidos
- Permisos: execute, approve_gates, create_collection otorgados al actor

**Bloqueo:** Rama incorrecta, fuentes ambiguas, permisos denegados.

**Propuesta:** `result: READY` si todos los checks pasan; `result: UNCERTAIN` si falta información.

**Decisión requerida:** `decision_ref: human:<actor>` (ej: `human:qa-lead`). Sin ella, G0 no aprueba.

## Outputs

- **execution-plan.yaml:** DAG, task list, dependencies, gate criteria
- **task-ledger.yaml:** Task tracking (status, owner, timestamps, results)
- **gate-register.yaml:** Gate proposals and decisions (G0–G6)

**Ubicación:** `.iap_kbm/postman-test-automation/runs/<run-id>/`

## References

Consultar:
- `references/contract.md` — Especificación completa de inputs, outputs, precondiciones, postcondiciones, readiness, gates.
- `references/technical-guidance.md` — Procedimiento detallado de validación, DAG, manejo de bloqueos, ejemplos.
- `references/output-path-policy.md` — Rutas de artefactos.

## Tests

- `test_orchestrator_dag.py`: DAG sin ciclos, validación de dependencias, transitividad.
- `test_orchestrator_gates.py`: Gate register estructura, HIL enforcement (decision_ref requerido).
- `test_orchestrator_integration.py`: Greenfield simple end-to-end (scope → plan).
