---
name: postman-test-data-manager
description: Diseño de datos de prueba aislados, fixtures, cleanup y recuperación externa.
metadata:
  version: 0.1.0
  activation: "Recepción de automation-context.yaml con G1 aprobado."
  gate: "G3 (Test Data Ready)"
  inputs: "TC, TDR, FDT, restricciones de ambiente"
  outputs: "TDA, test-data-manifest.yaml, cleanup-strategy.yaml, propuesta G3"
  outputs:
    - type: TEST-DATA-PLAN
      description: "Test Data Plan"
      path: "testing/<microservice>/"
---

# postman-test-data-manager (T03)

**MVP 2: Test Automation.** Gestión de datos de prueba aislados. Diseñar datasets, fixtures, factories/seeds, cleanup externo. Cada TC ejecuta de forma independiente sin contaminación entre runs.

## Procedimiento

1. Validar restricciones de ambiente y permisos
2. Diseñar datasets por TC (precondiciones, test_run_id único)
3. Definir factories/seeds para creación de datos
4. Especificar cleanup strategy (externo, idempotente, tolerante a fallos)
5. Verificar aislamiento: dos ejecuciones no contaminan
6. Registrar ownership y dependencias
7. Emitir TDA, test-data-manifest.yaml, cleanup-strategy.yaml
8. Proponer G3

## Gate: G3 Test Data Ready

**Criterio:** Datos aislados por ejecución, cleanup definido y verificado, sin PII sin autorización.

**Bloqueo:** Datos reales no autorizados, secretos hardcodeados, cleanup no idempotente, PII visible.

**Propuesta:** evidence_ref → test-data-manifest.yaml, cleanup-strategy.yaml

## Outputs

- **TDA:** Documento OKF-001 con arquitectura de datos, test_run_id scheme, PII policy, cleanup responsabilidades
- **test-data-manifest.yaml:** Inventario de datasets, fixtures, factories por TC, ownership, cleanup trigger
- **cleanup-strategy.yaml:** Plan de recuperación (scripts, dependencias, timeout, retry, alert)

## Tests

- `test_data_isolation.py`: Dos ejecuciones del mismo TC → datasets independientes
- `test_cleanup_idempotence.py`: Cleanup ejecutado dos veces → éxito (no falla)
- `test_pii_masking.py`: Datos sensibles son masked o sintéticos (no hardcoded reales)
