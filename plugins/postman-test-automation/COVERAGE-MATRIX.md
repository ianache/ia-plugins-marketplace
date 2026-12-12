# Test Case Coverage Matrix

**Status:** Placeholder para MVP 2 (Test Automation)

## Propósito

Rastrear cobertura de test cases (TC) → Automatización (AT) → Ejecución (EXEC) → Evidencia (EVD) a través del ciclo de vida. Detectar:
- TC sin automatización
- Automatización sin TC aprobado
- Regresiones (TC que antes pasaban, ahora fallan)
- Flakiness (ejecuciones intermitentes)

## Estructura (Proyectado para MVP 2)

```yaml
coverage_matrix:
  product: cgo
  microservice: customer-service
  as_of: "2026-12-11T10:00:00Z"
  
  functionalities:
    - fdt_id: FDT-001
      title: "Registrar distribuidor"
      endpoint: "/distributors"
      method: POST
      test_cases:
        - tc_id: TC-001
          title: "Registro exitoso"
          status: AUTOMATED     # AUTOMATED, PARTIAL, NOT_AUTOMATED
          cases: 1
          assertions: 8
          pass_rate: 100%       # (desde último EXEC)
          flakiness: 0%
          last_execution: "2026-12-11T09:45:00Z"
        - tc_id: TC-002
          title: "RUC duplicado"
          status: NOT_AUTOMATED
          reason: "En backlog, no aprobado aún"
          
  metrics:
    total_functionalities: 3
    total_test_cases: 15
    automated: 10
    partial: 2
    not_automated: 3
    automation_rate: 66.7%
    
  regression:
    last_full_run: "2026-12-11T09:00:00Z"
    regressions_detected: 0
    flaky_tests: []
```

## Métricas Planeadas

| Métrica | Definición | Uso |
|---|---|---|
| **Automation Rate** | (AUTOMATED + PARTIAL) / Total TC | Cobertura general |
| **Pass Rate** | Passed / Executed (última suite) | Calidad actual |
| **Flakiness Rate** | Runs con resultado inconsistente / Total runs | Estabilidad |
| **Regression** | Test que pasaba, ahora falla | Alerta temprana |
| **Coverage by AC** | AC con al menos 1 TC | Completitud de reqs |

## Pobladores (MVP 2+)

- **T05 (Reviewer):** Popula `automation: AUTOMATED|PARTIAL|NOT_AUTOMATED`
- **T06 (Executor):** Popula `pass_rate`, `flakiness`, `last_execution` tras cada run
- **Metrics Collector:** Agrega datos a nivel de producto/release

## Consumidores

- QA Lead: Visualiza gaps de automatización
- DevOps: Detecta regresiones temprano
- Product: Reporta cobertura a stakeholders

---

**Será integrado en MVP 2 (Task 05 — Automation Reviewer)**
