# Documentación — Postman Test Automation Plugin

## 1. Propósito y Principios FCTM

Este plugin construye, preserva y evoluciona el patrimonio de pruebas funcionales automatizadas de APIs HTTP, organizadas por **Funcionalidad** (identidad persistente), no por endpoint. Cada funcionalidad (FDT) agrupa test cases (TC) que validan su comportamiento según Acceptance Criteria (AC) aprobados. Las User Stories (US) crean o evolucionan funcionali dades; los TC aportan cobertura.

**Principios FCTM (Functionality-Centric Test Management):**
- **Functionality-Centric:** Organizar por funcionalidad persistente (FDT), no por URL.
- **Evolution-Aware:** Evolucionar pruebas preservando cobertura vigente.
- **Traceability-Driven:** Vincular FDT ← US ← AC ← TC ← requests en Collection.
- **Self-Contained:** TC autónomos y repetibles.
- **Data-Isolated:** Datos controlados y aislados por ejecución.
- **Automation-Ready:** Ejecución Postman/Newman determinista.
- **Agent-Ready:** Contratos explícitos, gates, evidencia registrada.
- **Metrics-Driven:** Indicadores por funcionalidad y TC.

Excluyen cobertura: pruebas WEB, MOBILE, carga (k6), servicios orientados a eventos.

## 2. Arquitectura y DAG

El flujo de automatización Postman/Newman es un **Directed Acyclic Graph (DAG)** de siete skills coordinados por un orquestador:

```
G0 → T01 → G1 → T02 → G2 ─┐
              └→ T03 → G3 ─┴→ T04 → G4 → T05 → G5 → T06 → G6

T01: Context & Impact Analyzer
T02: Collection Designer
T03: Test Data Manager
T04: Test Case Automator
T05: Automation Reviewer
T06: Newman Executor
```

Cada nodo es un gate (G0–G6) donde una propuesta de readiness requiere aprobación humana explícita (`decision_ref: human:<actor>`) antes de habilitar tareas dependientes. No hay autoaprobación; toda decisión es registrada en `gate-register.yaml` bajo `.iap_kbm/postman-test-automation/runs/<run-id>/`.

**Características del DAG:**
- **G0 (Scope & Authorization):** Alcance, fuentes, rama y permisos aprobados.
- **G1 (Context & Impact Ready):** FDT, TC e impacto identificados.
- **G2 (Collection Design Ready):** Estructura FCTM consistente, sin duplicados.
- **G3 (Test Data Ready):** Datos aislados, cleanup definido.
- **G4 (Automation Implementation Ready):** Colección con requests y Assertions.
- **G5 (Automation Quality Ready):** Revisión independiente satisfactoria.
- **G6 (Execution & Handoff Ready):** Evidencia Newman y resultados consolidados.

## 3. Modos de Operación

| Modo | Comportamiento | Entrada | Salida |
|---|---|---|---|
| **Greenfield** | Crear Collection desde FDT, OpenAPI, TC aprobados | FDT nuevo, TC nuevo, OpenAPI | Collection v2.1, test-automation-report.yaml |
| **Brownfield** | Inventariar Collection existente, identificar huérfanos, recuperar trazabilidad | Collection existente, FDT nuevo, TC | automation-context.yaml con gaps |
| **Evolution** | Comparar baseline verificable, aplicar delta preservando TC no afectados | Baseline Collection (commit/sha), TC delta | Collection actualizada, impacto documentado |
| **Regression** | Ejecutar pruebas existentes sin modificar implementación | Collection existente, suite | Resultados Newman sin cambios de código |

**Bloqueo:** Sin baseline en modes evolution/regression. Sin TC aprobados. Funcionalidad ambigua. Colección sin esquema válido.

## 4. Contrato de Gates

Cada gate declara:
- **Gate ID:** G0 a G6
- **Task:** Skill responsable
- **Criterio:** Condición de aprobación
- **Bloqueo:** Qué causa NOT_READY
- **Propuesta:** `result` (READY/CONDITIONAL/NOT_READY), `checks[]`, `evidence_ref`
- **Decisión:** `approved: true|false`, `decision_ref: human:<actor>`, `notes`

**Ejemplo: G1 (Context & Impact Ready)**
```yaml
gates:
  - id: G1
    task: T01
    criteria: "FDT, TC e impacto identificados, trazabilidad clara"
    checks:
      - name: "all_tc_approved"
        status: pass
        evidence: "tc_list all have status=APPROVED"
      - name: "fdt_mapped"
        status: pass
        evidence: "every TC has fdt_ref"
    proposal:
      result: READY
      timestamp: "2026-12-11T10:30:00Z"
      proposed_by: "T01"
      evidence_ref: ["automation-context.yaml", "test-impact-matrix.yaml"]
    decision:
      approved: null  # Awaiting human
      decision_ref: null  # Waiting for decision: human:qa-lead
      timestamp: null
```

Sin `decision_ref` a un actor humano, el gate bloquea tareas dependientes.

## 5. Test Cases (TC) y Funcionalidades (FDT)

**Funcionalidad (FDT):** Identidad persistente en el sistema. Ejemplo: "Registrar distribuidor" (endpoint `/distributors`, POST).

**Test Case (TC):** Validación de comportamiento funcional contra AC. Ejemplo: "Registrar distribuidor con RUC válido → status 201, distribuidor en DB".

**Fases de un TC:** Responsabilidades lógicas, no necesariamente 4 requests:
1. **Setup:** Precondiciones (fixtures, datos iniciales).
2. **Execute:** Invocación del endpoint bajo prueba.
3. **Verify:** Aserciones sobre respuesta (status, payload, side effects).
4. **Teardown:** Cleanup (eliminar recursos generados).

**Naming:** `[TC-ID][PHASE][CATEGORY][SEQUENCE] Description`
- `[TC-001][SETUP][DATA][01] Fixture created`
- `[TC-001][EXECUTE][HTTP][01] Status is 201`
- `[TC-001][VERIFY][PAYLOAD][01] ID exists`
- `[TC-001][TEARDOWN][DATA][01] Fixture removed`

**Dimensiones de verificación:** HTTP Status, Payload (schema), API Contract (headers), Business Rules, Side Effects, Response Time.

## 6. Colecciones Postman y Estructura FCTM

**Ruta:** `codebase/<service>/test/functional/postman.json` (Postman Collection v2.1)

**Estructura (ejemplo sintético):**
```
customer-service (Collection)
├── FDT-001 | Registrar distribuidor
│   ├── TC-001 | Registro exitoso
│   │   ├── [01] Setup — Fixture created
│   │   ├── [02] Execute — Request POST /distributors
│   │   ├── [03] Verify — Status is 201
│   │   └── [04] Teardown — Fixture removed
│   ├── TC-002 | RUC duplicado
│   └── TC-003 | Campos obligatorios
├── FDT-002 | Actualizar distribuidor
└── FDT-003 | Consultar distribuidor
```

Cada TC se ejecuta individualmente. Trazabilidad reside en descripciones y manifiestos (TC-to-Request mapping), no en títulos. Se preservan AC literales y ausencias se registran.

## 7. Rutas de Salida y Pathmap

| Artefacto | Ruta |
|---|---|
| **Control operativo** | `.iap_kbm/postman-test-automation/runs/<run-id>/` |
| **Collection** | `codebase/<service>/test/functional/postman.json` |
| **Datos ejecutables** | `codebase/<service>/test/functional/data/` |
| **Recuperación** | `codebase/<service>/test/functional/scripts/` |
| **Suites** | `codebase/<service>/test/functional/suites/` |
| **Reporte compatible** | `<pack>/automated-tests/postman/<service>/postman-automation-report.yaml` |
| **Resultados Newman** | Artifacts de ejecución (JSON, HTML Allure) |
| **Evidencia QA** | Engineering Pack de QA (consolidado) |

**Pathmap:** `assets/pathmap.json` y `assets/pathmap.md` documentan rutas y patrones de resolución en contexto.

## 8. Estándar OKF-001

Copia de `plugins/STD-OKF-001-v0.4.0-stable.md` incluida en `standards/`. Define frontmatter obligatorio para documentos:
- `type` (FDT, TC, TDR, TDA, QTE, etc.)
- `id` (identificador único)
- `title`, `description`, `version`
- `status` (draft, stable; solo stable tras aprobación humana)
- `owner`, `classification`, `tags`, `product`, `pack`, `skill`, `generated.by`, `generated.at`, `sources`

Ningún cambio local permitido; propagación solo a través de `plugins/scripts/sync_std.py --apply` tras análisis de impacto y aprobación HIL.

## 9. Validadores

### validate_okf.py
```bash
python plugins/postman-test-automation/scripts/validate_okf.py <documento.md>
```
Valida frontmatter OKF-001 (tipos, campos obligatorios, formato YAML).

### validate_collection.py
```bash
python plugins/postman-test-automation/scripts/validate_collection.py <postman.json>
```
Valida Collection contra schema Postman Collection v2.1 (estructura, variables, requests, scripts).

### validate_pathmap.py
```bash
python plugins/postman-test-automation/scripts/validate_pathmap.py
```
Verifica pathmap.json: rutas válidas, cobertura completa, variables resueltas.

## 10. Integración con QA-Design

El skill `postman-automation` existente en `qa-design` v0.4.0 consolida TC READY en `test/functional/postman.json`. MVP 4 (Marketplace Integration) coordinará:
- Compatibilidad de contratos
- Extracción sin asumir validez de TC sin aprobación
- Paridad de funcionalidad
- Retiro gobernado una vez verificada la paridad

## 11. Decisiones Aprobadas

Ocho decisiones fueron aprobadas expresamente:
1. **D01:** Plugin independiente v0.1.0
2. **D02:** Seis especialistas (T01–T06) + un orquestador
3. **D03:** FDT como identidad funcional (no endpoint)
4. **D04:** Compatibilidad con qa-design
5. **D05:** Setup–Execute–Verify–Teardown + recuperación externa
6. **D06:** Collection por microservicio
7. **D07:** STD-RUN-001 y STD-OKF-001 sin nuevos tipos
8. **D08:** Migración gobernada del skill existente

## 12. Limitaciones y Estado

Este documento consolida la especificación aprobada. MVP 1 crea el foundation (orquestador, contratos, T01–T02). La implementación debe verificar:
- Commit vigente del marketplace y STD-OKF-001
- Schemas completos (input/output de cada skill)
- Contrato real de Metrics Collector (MVP 3+)
- Ambientes autorizados y mecanismos de cleanup
- Compatibilidad Codex (empaquetado)

---

**Especificación:** `postman-test-automation-spec-v0.1.0.md` (secciones 1–9)
**Estándar OKF:** `standards/STD-OKF-001-v0.4.0-stable.md`
**Validadores:** `scripts/validate_*.py`
