---
name: postman-context-impact-analyzer
description: Análisis de FDT, OpenAPI, QTD y TC. Inventario de funcionalidades, impacto y trazabilidad.
metadata:
  version: 0.1.0
  activation: "Recepción de execution-plan.yaml con G0 aprobado."
  gate: "G1 (Context & Impact Ready)"
  inputs: "FDT, OpenAPI, QTD, TC list aprobados, Collection existente (brownfield/evolution)"
  outputs: "automation-context.yaml, test-impact-matrix.yaml, propuesta G1"
  outputs:
    - type: TC-ANALYSIS
      description: "Test Context Analysis"
      path: "testing/<microservice>/"
---

# postman-context-impact-analyzer (T01)

**Análisis de contexto e impacto.** Inventariar funcionalidades (FDT), test cases (TC), requests en Collection existente. Identificar huérfanos, conflictos, deltas respecto a baseline. Registrar exclusiones.

## Procedimiento

1. Validar fuentes y versiones (FDT, OpenAPI, QTD, TC)
2. Inventariar funcionalidades, TC y requests (brownfield solo)
3. Mapear TC → FDT
4. Identificar huérfanos y conflictos
5. Comparar con baseline (evolution/regression)
6. Emitir automation-context.yaml y test-impact-matrix.yaml
7. Proponer G1

## Gate: G1 Context & Impact Ready

Criterio: Contexto e impacto verificables, trazabilidad clara.
Bloqueo: TC no aprobados, FDT ambiguo, contratos ausentes.
Propuesta: evidence_ref → automation-context.yaml, test-impact-matrix.yaml

## References

- `references/contract.md` — Especificación completa
- `references/technical-guidance.md` — Procedimiento detallado
- `references/output-path-policy.md` — Rutas de artefactos
