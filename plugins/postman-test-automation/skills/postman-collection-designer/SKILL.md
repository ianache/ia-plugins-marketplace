---
name: postman-collection-designer
description: Diseño de estructura FCTM de Collection. Mapeo de TC a identidad funcional, folders, fases.
metadata:
  version: 0.1.0
  activation: "Recepción de automation-context.yaml con G1 aprobado."
  gate: "G2 (Collection Design Ready)"
  inputs: "automation-context.yaml, FDT, test-impact-matrix.yaml, baseline Collection"
  outputs: "collection-design.yaml, suite-manifest.yaml, propuesta G2"
  outputs:
    - type: COLLECTION-DESIGN
      description: "Postman Collection Design"
      path: "testing/<microservice>/"
---

# postman-collection-designer (T02)

**Diseño de estructura FCTM de Collection.** Mapear TC a identidad funcional (FDT), definir folders, fases (Setup, Execute, Verify, Teardown). Preservar cobertura vigente.

## Procedimiento

1. Mapear cada TC a su FDT
2. Definir folder structure (Collection → FDT → TC → Fases)
3. Identificar endpoint principal y referencias adicionales
4. Detectar colisiones de nombres y pérdida de cobertura
5. Emitir collection-design.yaml y suite-manifest.yaml
6. Proponer G2

## Gate: G2 Collection Design Ready

Criterio: Estructura FCTM consistente, sin duplicados, cobertura preservada.
Bloqueo: Pérdida de TC, colisiones de nombres.
Propuesta: evidence_ref → collection-design.yaml, suite-manifest.yaml
