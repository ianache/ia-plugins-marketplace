---
name: postman-context-impact-analyzer
description: Análisis de FDT, OpenAPI, QTD y TC. Inventario de funcionalidades, impacto y trazabilidad.
metadata:
  version: 0.1.0
  activation: "Recepción de execution-plan.yaml con G0 aprobado."
  gate: "G1 (Context & Impact Ready)"
  inputs: "FDT, OpenAPI, QTD, lista de TC aprobados, Collection existente (si modo brownfield/evolution)."
  outputs: "TC-ANALYSIS OKF document to testing/<microservice>/context/"
---
# T01: Context & Impact Analyzer
Inventariar funcionalidades (FDT), test cases (TC), y requests en Collection existente (brownfield).
