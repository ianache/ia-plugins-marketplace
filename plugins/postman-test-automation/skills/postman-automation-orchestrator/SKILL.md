---
name: postman-automation-orchestrator
description: Orquestar la automatización funcional de APIs: valida alcance, construye DAG (T01–T06), coordina skills, gestiona gates HIL y genera artefactos operativos alineados a STD-RUN-001.
metadata:
  version: 0.3.0
  activation: "Solicitud de automatización Postman/Newman: Greenfield, Brownfield, Evolution o Regression."
  gate: "G0 (Scope & Authorization) → G1–G6 (task gates)"
  inputs: "Escenario, microservicio, rama, commit, permisos, FDT, OpenAPI, QTD/TC."
  outputs: "run.yaml, plan.yaml, ledger.yaml, gates.yaml (STD-RUN-001); documentos OKF en testing/<microservice>/"
---

# postman-automation-orchestrator

**Orquestador del flujo FCTM de Postman/Newman.** Valida alcance, construye un DAG sin ciclos (T01–T06), asigna tareas a skills especializados, verifica contratos, registra decisiones Human-in-the-Loop (HIL) y genera artefactos operativos según STD-RUN-001.

## Objetivo

Coordinar la automatización funcional de APIs HTTP desde la especificación de scope hasta la entrega de planes de ejecución y artefactos OKF verificables. No ejecuta tareas; delega a seis skills especializados mediante un DAG que respeta dependencias y gates de aprobación.

## Activación y Escenarios

- **Greenfield**: APIs nuevas sin cobertura de test; construir colección y casos desde OpenAPI.
- **Brownfield**: APIs existentes con tests parciales; recuperar QTD, ampliar cobertura.
- **Evolution**: Cambios a APIs existentes; verificar compatibilidad, impacto en tests.
- **Regression**: Validar que cambios no rompan automatización existente; suite completa.

## Ejecución

1. **Recibir entrada:** Escenario, microservicio, rama, commit, permisos, fuentes (FDT, OpenAPI, QTD/TC).
2. **Ejecutar workflow:** `python skills/postman-automation-orchestrator/scripts/workflow.py init --run-id <run-id> --scenario <greenfield|brownfield|evolution|regression> --microservice <name>` (núcleo STD-RUN-001).
   - Crea `.iap_kbm/postman-test-automation/runs/<run-id>/` con `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl` y `tasks/<Tx>/`.
3. **G0 Scope & Authorization:** Validar rama, fuentes, permisos.
4. **Asignar tasks T01–T06:** Según DAG y dependencias del escenario; cada task produce documentos OKF.
5. **G1–G6 HIL gates:** Solicitar revisión humana y decisión explícita (`human:<actor>`) para avanzar; `READY` técnico ≠ `APPROVED`.
6. **Producir artefactos OKF:** Routing a `testing/<microservice>/` según `pathmap.json`; verificar ubicación.
7. **Cierre:** Handoff a siguiente fase o auditoría final.

## Protocolo Epistémico (CA-04.3 de RF-04)

Este pack produce artefactos operativos y documentos OKF que son línea base para ejecución de tests. Los documentos se promocionan a `stable` al cierre de gates finales. Si un proceso downstream continúa sin aprobar el gate final, registrar en su `ledger.yaml` que procede bajo `x-condition: waived-upstream`.

## Gates

| Gate | Título | Criterio |
|------|--------|----------|
| G0 | Scope & Authorization | Rama, fuentes, permisos aprobados. Decide: `human:<actor>`. Bloquea G1. |
| G1 | Context Analysis | TC-ANALYSIS producido; impacto documentado. |
| G2 | Collection Design | COLLECTION-DESIGN producido; endpoints validados. |
| G3 | Test Data Plan | PTA (plan de datos de test) producido; ciclo de limpieza definido. |
| G4 | Test Case Mapping | TC-MAPPING producido; trazabilidad QTD→Postman verificada. |
| G5 | Automation Review | AUTOMATION-REVIEW producido; calidad de suite evaluada. |
| G6 | Execution Ready | NEWMAN-RESULTS generado; suite lista para ejecución. |

## Documentos y Gobierno

- **Operativos y control:** `.iap_kbm/postman-test-automation/runs/<run-id>/` (STD-RUN-001).
- **Documentos OKF:** `testing/<microservice>/{context,collection,data,mapping,review,results}/` (routing via `pathmap.json`).
- **STD-OKF-001 v0.4.0-stable:** Perfil objetivo. Ejecutar `python scripts/validate_okf.py <documento.md>` y registrar resultados.
- **Sin auto-aprobación:** Identidad humana en YAML es declaración, no autenticación. Decisión explícita requerida.

## Recursos

- `references/contract.md` — Especificación completa: inputs, outputs, precondiciones, postcondiciones, readiness.
- `references/workflow-contract.md` — Contrato de skills: orden, gates, consumidores, handoff.
- `references/gate-checklist.md` — Criterios de aprobación detallados por gate.
- `references/technical-guidance.md` — Procedimiento detallado: validación, DAG, manejo de bloqueos, casos.
- `references/output-path-policy.md` — Rutas de artefactos y routing via pathmap.
- `templates/` — Plantillas YAML para artefactos operativos.
- `scripts/workflow.py` — Definición de SPEC (STD-RUN-001).
- `scripts/validate.py` — Validador del orchestrador (STD-OKF-001 compliance).
- `tests/` — Validación de DAG, gates, integración end-to-end.

## Tests

- `test_orchestrator_dag.py`: DAG sin ciclos, validación de dependencias, transitividad, escenarios.
- `test_orchestrator_gates.py`: Gate register estructura, HIL enforcement (decision_ref requerido), bloqueos.
- `test_orchestrator_integration.py`: Ciclo completo por escenario (init → G0 → T01–T06 → Gn).
