# Workflow contract

Contrato de skills especializados del flujo FCTM (Functional Test Creation & Management) de Postman/Newman.

| Orden | Skill | Gate | Output OKF | Consumidor |
|---|---|---|---|---|
| 1 | postman-context-impact-analyzer (T01) | G1 | TC-ANALYSIS | postman-collection-designer (T02) |
| 2 | postman-collection-designer (T02) | G2 | COLLECTION-DESIGN | postman-test-data-manager (T03) |
| 3 | postman-test-data-manager (T03) | G3 | PTA | postman-test-case-automator (T04) |
| 4 | postman-test-case-automator (T04) | G4 | TC-MAPPING | postman-automation-reviewer (T05) |
| 5 | postman-automation-reviewer (T05) | G5 | AUTOMATION-REVIEW | postman-newman-executor (T06) |
| 6 | postman-newman-executor (T06) | G6 | NEWMAN-RESULTS | Auditoría / Ejecución |

## Gate control

**Propuesta técnica (`propose-gate`):**
- Resultado: `READY`, `CONDITIONAL`, o `NOT_READY`
- Estado inicial: `PENDING` en `gates.yaml`

**Aprobación (`approve-gate`):**
- Requerida: `--actor human:<id>` (ej: `human:qa-lead`)
- Evidencia: referencia a archivo o evidencia explícita
- Efecto: Transición gate a `APPROVED`; dependientes pueden avanzar

**Bloqueo:**
- Task no avanza si gates requeridos en `requires_gates` no están `APPROVED`
- Gates dependen de tareas anteriores (`after` field): G1 tras T01, G2 tras T02, etc.

## Handoff interoperable

Cada task produce un documento OKF con esta estructura mínima:

```yaml
# Task Output (documento OKF generado por skill)
---
name: <documento_id>
type: <TC-ANALYSIS|COLLECTION-DESIGN|PTA|TC-MAPPING|AUTOMATION-REVIEW|NEWMAN-RESULTS>
metadata:
  version: <SemVer>
  run_id: <run-id>
  microservice: <microservice>
  scenario: <greenfield|brownfield|evolution|regression>
  created_by: <skill_name>
  created_at: <ISO-8601>
  status: draft|review|approved|stable

---

# Content (OKF-001 compliant)

## Executive Summary
...

## Results/Findings
...

## References
- Upstream document: <path/to/previous/output>
- Traceability: Link to task ledger
- Evidence: `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/<Tx>/evidence/`

x-condition: <none|waived-upstream|...>  # Only if exceptional
```

**Routing:** Documento va a `testing/<microservice>/<output_type>/` según `pathmap.json`.

**Consumidor expectativas:**
- Documento en ruta declarada al finalizar task
- Formato OKF-001; validación pasada
- Trazabilidad: upstream reference y evidence link incluidos
- Status: `draft` durante task, `review` tras propuesta de gate, `approved` tras decisión HIL

## No-autoaprobación

- Identidad humana en YAML (`human:<actor>`) es **declaración**, no autenticación
- Aprobaciones requieren ejecución explícita de `approve-gate` (por CLI o run-plan interface)
- Tests locales no validan identidad; solo verifican estructura YAML

## Escenarios

### Greenfield
Todas las tareas T01–T06 ejecutadas en secuencia lineal.

### Brownfield
T01–T06 ejecutadas; T03/T04 pueden omitir acciones si datos/mapeos ya existen (declarar en evidence).

### Evolution
T01–T06 con énfasis en impacto (T01) y cambios a colección (T02); T03–T06 reutilizan datos/mapeos previos si compatible.

### Regression
Todas tareas ejecutadas; T01/T02 sin cambios (reutilizar); T04–T06 ejecutar suite completa para validar no-regresión.

**Omisión:** Si una tarea se omite en un escenario, marcar gate correspondiente con `omitted: {}` en `plan.yaml`.
