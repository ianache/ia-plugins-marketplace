---
name: postman-collection-designer
description: Diseño de estructura FCTM de Collection. Mapeo de TC a identidad funcional, folders, fases y suites.
metadata:
  version: 0.1.0
  activation: "Recepción de automation-context.yaml con G1 aprobado."
  gate: "G2 (Collection Design Ready)"
  inputs: "automation-context.yaml, FDT, test-impact-matrix.yaml, baseline Collection (si evolution/regression)."
  outputs: "COLLECTION-DESIGN OKF document to testing/<microservice>/collection/"
---
# T02: Collection Designer
Diseñar estructura FCTM de Collection: carpetas por FDT, TC dentro de cada FDT, fases (Setup, Execute, Verify, Teardown).
