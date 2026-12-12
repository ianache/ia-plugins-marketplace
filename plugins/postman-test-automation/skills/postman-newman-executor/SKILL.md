---
name: postman-newman-executor
description: Ejecución Newman determinista, normalización de resultados, cleanup y recuperación.
metadata:
  version: 0.1.0
  gate: "G6 (Execution & Handoff Ready)"
---

# postman-newman-executor (T06)

**MVP 3: Execution Engineering.** Ejecutar Collection en ambiente autorizado con Newman. Capturar resultados. Normalizar. Registrar cleanup. Proponer G6.

## Procedure

1. Verificar ambiente y permisos
2. Ejecutar Newman: `newman run postman.json`
3. Capturar JSON, códigos de salida, evidencia
4. Normalizar resultados a standard format
5. Verificar cleanup (activar recuperación si falla)
6. Generar reporte con resultados
7. Proponer G6

## Gate: G6 Execution & Handoff Ready

Criterio: Ejecución verificable, resultados normalizados, cleanup verificado.
Propuesta: evidence_ref → newman-results.json, normalized-results.yaml
