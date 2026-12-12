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
