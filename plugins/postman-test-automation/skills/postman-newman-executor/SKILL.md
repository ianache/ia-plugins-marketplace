---
name: postman-newman-executor
description: Ejecución Newman determinista, normalización de resultados, cleanup y recuperación.
metadata:
  version: 0.1.0
  activation: "Recepción de postman.json con G5 aprobado."
  gate: "G6 (Execution & Handoff Ready)"
  inputs: "Collection (postman.json), environment variables, test_run_id"
  outputs: "newman-results.json, normalized-results.yaml, allure-results/, evidence.jsonl"
  outputs:
    - type: NEWMAN-RESULTS
      description: "Newman Execution Results"
      path: "testing/<microservice>/"
---

# postman-newman-executor (T06)

**MVP 3: Execution Engineering.** Ejecutar Collection con Newman en ambiente autorizado. Capturar resultados brutos. Normalizar a formato estándar. Verificar cleanup. Generar Allure reportes. Proponer G6.

## Procedimiento

1. **Validar ambiente:** Verificar conectividad, permisos, variables de ambiente
2. **Ejecutar Newman:** `newman run postman.json --environment env.json --reporters json,allure`
3. **Capturar resultados:** JSON bruto de Newman, códigos de salida, timings
4. **Normalizar:** Convertir a STD-RUN-001 normalized format
5. **Verificar cleanup:** Validar que cleanup scripts ejecutaron (idempotent)
6. **Generar reportes:** Allure HTML, métricas, evidencia
7. **Proponer G6**

## Gate: G6 Execution & Handoff Ready

**Criterio:** Ejecución verificable, resultados normalizados, cleanup exitoso, reportes generados.

**Bloqueo:** Newman falló, cleanup no idempotente, resultados no normalizables.

**Propuesta:** evidence_ref → [newman-results.json, normalized-results.yaml, allure-results/]

## Outputs

- **newman-results.json:** Raw Newman execution output (passes, failures, timings)
- **normalized-results.yaml:** STD-RUN-001 normalized format (run_id, results[], summary)
- **allure-results/:** Allure HTML report with charts and test history
- **evidence.jsonl:** Execution logs, cleanup verification, error handling

## Tests

- `test_newman_execution.py`: Newman runs and returns valid JSON
- `test_result_normalization.py`: Raw results normalize to STD-RUN-001
- `test_cleanup_verification.py`: Cleanup scripts idempotent check passes
