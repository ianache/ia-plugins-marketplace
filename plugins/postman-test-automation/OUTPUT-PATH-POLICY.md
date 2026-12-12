# Output Path Policy — Postman Test Automation

## Artifact Routing

| Artefacto | Ruta | Responsable |
|---|---|---|
| **Control operativo** | `.iap_kbm/postman-test-automation/runs/<run-id>/` | Orquestador |
| **Colección Postman** | `codebase/<service>/test/functional/postman.json` | T04 (Test Case Automator) |
| **Datos ejecutables** | `codebase/<service>/test/functional/data/` | T03 (Test Data Manager) |
| **Scripts de recuperación** | `codebase/<service>/test/functional/scripts/` | T03 |
| **Suite manifest** | `codebase/<service>/test/functional/suites/manifest.yaml` | T02 (Collection Designer) |
| **Reporte compatible QA** | `<pack>/automated-tests/postman/<service>/postman-automation-report.yaml` | T05 (Reviewer) / T06 (Executor) |
| **Resultados Newman** | Artifacts de CI/CD | T06 |
| **Evidencia consolidada** | Engineering Pack de QA | QA (consolidación) |

## Run Control Artifacts

Bajo `.iap_kbm/postman-test-automation/runs/<run-id>/`:

```
<run-id>/
├── execution-plan.yaml          # DAG, tareas, dependencias (Orquestador)
├── task-ledger.yaml             # Tracking de tareas (Orquestador)
├── gate-register.yaml           # Propuestas y decisiones de gates (Orquestador)
├── gates/
│   ├── G0-proposal.yaml         # G0 propuesta
│   ├── G1-proposal.yaml
│   ├── G1-decision.yaml
│   └── ...
└── tasks/
    ├── T01/
    │   ├── automation-context.yaml
    │   ├── test-impact-matrix.yaml
    │   └── evidence.jsonl
    ├── T02/
    │   ├── collection-design.yaml
    │   ├── suite-manifest.yaml
    │   └── evidence.jsonl
    ├── T03/
    │   ├── test-data-manifest.yaml
    │   ├── cleanup-strategy.yaml
    │   └── evidence.jsonl
    ├── T04/
    │   ├── postman.json           # Colección generada (copia de control)
    │   ├── tc-request-mapping.yaml
    │   └── evidence.jsonl
    ├── T05/
    │   ├── automation-review-report.yaml
    │   └── findings.jsonl
    └── T06/
        ├── newman-results.json
        ├── normalized-results.yaml
        └── evidence.jsonl
```

## Naming Convention

**Run ID:** `RUN-<YYYYMMDD>-<sequence>`
- Ejemplo: `RUN-20261211-001`
- Único por día y secuencia

**Task ID:** `T<n>` (T01 a T06)

**Gate ID:** `G<n>` (G0 a G6)

**Collection:** `<service>-collection` o derivado de `<product>-<microservice>`

## Variable Resolution

Rutas contienen placeholders resueltos en contexto:

| Placeholder | Significado | Ejemplo |
|---|---|---|
| `<run-id>` | Identificador único de ejecución | `RUN-20261211-001` |
| `<service>` | Nombre del microservicio | `customer-service` |
| `<pack>` | Paquete de ingeniería (entrega) | `cgo-engineering-pack-v1.0` |
| `${CLAUDE_PLUGIN_ROOT}` | Raíz del plugin | `plugins/postman-test-automation/` |

## Pathmap Files

- **`assets/pathmap.json`:** Routing automático (usado por scripts)
- **`assets/pathmap.md`:** Documentación legible (referencia para humanos)

Ambos se mantienen sincronizados. Cambios a rutas requieren actualizar ambos archivos.

## Secretos y Credenciales

**Prohibido:**
- Tokens persistidos en Collection
- URLs con credenciales
- PII sin masking

**Recomendado:**
- Variables por rol (admin, user, guest)
- Valores por ambiente (qa, staging, prod)
- Credentials desde `.env` o manager externo

---

**Especificación:** `postman-test-automation-spec-v0.1.0.md` sección 10
