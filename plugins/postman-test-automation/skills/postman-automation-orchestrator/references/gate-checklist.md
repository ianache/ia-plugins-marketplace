# Gate Checklist

Criterios de aprobación detallados para cada gate (G0–G6) del orchestrador postman-test-automation.

## G0: Scope & Authorization

**Prerequisito:** Entrada del user (escenario, microservicio, rama, commit, permisos).

**Checks de Propuesta (`propose-gate`):**
- [ ] Escenario es válido: `greenfield|brownfield|evolution|regression`
- [ ] Microservicio especificado y coincide con estructura de código
- [ ] Rama actual o especificada es válida y contiene cambios a documentar
- [ ] Commit/SHA resolvible en el repositorio
- [ ] Fuentes requeridas (OpenAPI, QTD/TC, FDT si aplica) accesibles y no ambiguas:
  - OpenAPI: archivo válido, versión compatible (3.0+)
  - QTD/TC: documentos OKF-001 en rama o commit especificado
  - FDT (Functional Design Traceability): si existe, correlaciona con API spec
- [ ] Permisos del actor: `execute`, `approve_gates`, `create_collection` confirmados
- [ ] No hay conflictos con runs previos (run_id único, o sobreescritura explícita aprobada)

**Resultado técnico:** `READY` si todos pasan; `CONDITIONAL` si falta FDT o QTD (aplazable); `NOT_READY` si fuentes no resuelven o permisos denegados.

**Propuesta en `gates.yaml`:**
```yaml
G0:
  id: G0
  title: Scope & Authorization
  result: READY  # o CONDITIONAL/NOT_READY
  proposal_at: <ISO-8601>
  proposal_reason: "Escenario válido, fuentes resueltas, permisos confirmados."
  status: PENDING
```

**Decisión Requerida (`approve-gate`):**
- [ ] Revisor humano: QA lead, PM o equivalente (autoridad para scope/autorización)
- [ ] Evidencia: referencia a documento de aprobación, ticket, email, o comentario explícito
- [ ] Actor: `human:<id>` (ej: `human:qa-lead`, `human:pm-alice`)
- [ ] Decisión: `APPROVED` si acepta risk/scope; `BLOCKED` si rechaza

**Aprobación en `gates.yaml`:**
```yaml
G0:
  status: APPROVED
  decision_at: <ISO-8601>
  decision_by: human:qa-lead
  decision_reason: "Scope autorizado. FDT-002 referenciado. Permisos confirmados."
  decision_evidence: "TICKET-#456, comments @qa-lead"
```

**Bloquea:** G1–G6 (no avanzan sin G0 APPROVED).

---

## G1: Context Analysis (T01: postman-context-impact-analyzer)

**Prerequisito:** G0 APPROVED; T01 completo.

**Checks de Propuesta:**
- [ ] Documento TC-ANALYSIS producido en `testing/<microservice>/context/TC-ANALYSIS-RUN-###.md`
- [ ] Formato OKF-001 v0.4.0-stable válido (`validate_okf.py` passa)
- [ ] Secciones obligatorias presentes:
  - Resumen ejecutivo: descripción del alcance de APIs analizadas
  - Endpoints: lista de endpoints con métodos, parámetros, respuestas
  - Impacto: cambios desde last run, afectados, riesgos identificados
  - Dependencias: APIs externas, bases de datos, estado compartido
  - Traceability: referencias a FDT, cambios upstream
- [ ] Metadatos:
  - `metadata.scenario`: coherente con plan
  - `metadata.microservice`: coincide con entrada
  - `metadata.created_by: postman-context-impact-analyzer`
  - `metadata.status: draft`
- [ ] Evidencia: archivo TC-ANALYSIS enlazado en `tasks/T01/evidence/`

**Resultado técnico:** `READY` si documento válido y completo; `CONDITIONAL` si falta sección menor; `NOT_READY` si está vacío o mal formado.

**Decisión Requerida:**
- [ ] Revisor: Analyst o QA engineer especializado en APIs del microservicio
- [ ] Verifica: endpoints coinciden con OpenAPI, cambios correctamente identificados, riesgos concretos
- [ ] Actor: `human:<analyst>`
- [ ] Decisión: `APPROVED` si contexto correcto; `BLOCKED` si riesgos no mitigables

**Bloquea:** G2 (T02 no comienza sin G1 APPROVED).

---

## G2: Collection Design (T02: postman-collection-designer)

**Prerequisito:** G1 APPROVED; T02 completo.

**Checks de Propuesta:**
- [ ] Documento COLLECTION-DESIGN producido en `testing/<microservice>/collection/COLLECTION-DESIGN-RUN-###.md`
- [ ] Formato OKF-001 válido
- [ ] Secciones obligatorias:
  - Colección Postman: estructura (carpetas, variables de entorno, pre-request scripts si aplica)
  - Endpoints mapeados: cada endpoint en TC-ANALYSIS tiene request en colección
  - Variables: globales, de entorno, de test necesarias declaradas
  - Autenticación: si requiere, flujo descrito (Bearer, OAuth, API Key, etc.)
  - Validación: tests básicos (status code, response schema si aplica)
- [ ] Archivo JSON de colección generado: `codebase/<microservice>/tests/functional/Postman.json` (formato Postman Collection v2.1)
- [ ] Validación JSON: archivo parse sin errores, estructura válida

**Resultado técnico:** `READY` si colección válida y completa; `CONDITIONAL` si requiere validación manual; `NOT_READY` si JSON inválido.

**Decisión Requerida:**
- [ ] Revisor: QA engineer especializado en Postman/colecciones
- [ ] Verifica: endpoints correctos, variables resueltas, autenticación funcional
- [ ] Prueba manual opcional: ejecutar colección contra staging/mock
- [ ] Actor: `human:<qa-engineer>`
- [ ] Decisión: `APPROVED` si ready para tests

**Bloquea:** G3 (T03 no comienza sin G2 APPROVED).

---

## G3: Test Data Plan (T03: postman-test-data-manager)

**Prerequisito:** G2 APPROVED; T03 completo.

**Checks de Propuesta:**
- [ ] Documento PTA (Plan de Test Automation) producido en `testing/<microservice>/data/PTA-RUN-###.md` (alias TEST-DATA-PLAN)
- [ ] Formato OKF-001 válido
- [ ] Secciones obligatorias:
  - Datos de entrada: ejemplos de payloads, parámetros válidos
  - Ciclo de vida: datos creados, estado durante ejecución, limpieza post-test
  - Aislamiento: datos de test no contaminan datos compartidos
  - Idempotencia: limpieza re-ejecutable sin fallos
  - PII/Sensibilidad: mascareo o no-inclusión de datos sensibles
- [ ] `test-data-manifest.yaml`: índice de datasets, referencias a T02 (colección)
- [ ] Validación cleanup: script o procedimiento de limpieza definido y probado

**Resultado técnico:** `READY` si plan válido y limpieza probada; `CONDITIONAL` si requiere prueba en stage; `NOT_READY` si no hay procedimiento de limpieza.

**Decisión Requerida:**
- [ ] Revisor: Data engineer o QA lead
- [ ] Verifica: limpieza no deja residuos, datos PII manejados correctamente
- [ ] Prueba: si posible, ejecutar limpieza en base de datos test
- [ ] Actor: `human:<data-engineer>`
- [ ] Decisión: `APPROVED` si limpieza es idempotente y segura

**Bloquea:** G4 (T04 no comienza sin G3 APPROVED).

---

## G4: Test Case Mapping (T04: postman-test-case-automator)

**Prerequisito:** G3 APPROVED; T04 completo.

**Checks de Propuesta:**
- [ ] Documento TC-MAPPING producido en `testing/<microservice>/mapping/TC-MAPPING-RUN-###.md`
- [ ] Formato OKF-001 válido
- [ ] Secciones obligatorias:
  - Mapeo QTD → Postman: cada test case en QTD (si existe) → request + tests en colección
  - Oracle preservation: lógica de verificación (assertions, validaciones) documentada
  - Cobertura: todas funcionalidades en COLLECTION-DESIGN cubiertas por casos
  - Trazabilidad: referencias a FDT, cambios en endpoints desde TC-ANALYSIS
- [ ] Validación lógica: requests sintácticamente válidas, tests ejecutables
- [ ] Evidencia: `tasks/T04/evidence/` incluye trace de mapeo completo

**Resultado técnico:** `READY` si mapeo completo y consistente; `CONDITIONAL` si cobertura incompleta pero documentada; `NOT_READY` si lógica de test inválida.

**Decisión Requerida:**
- [ ] Revisor: QA lead o test automation engineer
- [ ] Verifica: cobertura de requisitos (si FDT existe), lógica de asserts correcta
- [ ] Actor: `human:qa-lead`
- [ ] Decisión: `APPROVED` si ready para ejecución; `BLOCKED` si requiere remediation

**Bloquea:** G5 (T05 no comienza sin G4 APPROVED).

---

## G5: Automation Review (T05: postman-automation-reviewer)

**Prerequisito:** G4 APPROVED; T05 completo.

**Checks de Propuesta:**
- [ ] Documento AUTOMATION-REVIEW producido en `testing/<microservice>/review/AUTOMATION-REVIEW-RUN-###.md`
- [ ] Formato OKF-001 válido
- [ ] Secciones obligatorias:
  - Calidad de suite: cobertura (%), mantenibilidad, estabilidad
  - Hallazgos: gaps, issues, recomendaciones
  - Readiness: suite lista para ejecución (SÍ/NO/CONDICIONAL)
  - Riesgos: blockers identificados, mitigación propuesta
- [ ] Validación de suite Postman:
  - Colección parse correctamente
  - Todos los tests tienen assertions
  - Variables resueltas (no referencias rotas)
  - Pre-request scripts (si existen) sintácticamente válidos

**Resultado técnico:** `READY` si suite de buena calidad; `CONDITIONAL` si hay gaps menores documentados; `NOT_READY` si hallazgos críticos.

**Decisión Requerida:**
- [ ] Revisor: QA lead o test automation engineer senior
- [ ] Verifica: hallazgos concretos, mitigación clara, suite operativa
- [ ] Actor: `human:qa-lead`
- [ ] Decisión: `APPROVED` si ready; `BLOCKED` si riesgos críticos sin mitigación

**Bloquea:** G6 (T06 no comienza sin G5 APPROVED).

---

## G6: Execution Ready (T06: postman-newman-executor)

**Prerequisito:** G5 APPROVED; T06 completo.

**Checks de Propuesta:**
- [ ] Documento NEWMAN-RESULTS producido en `testing/<microservice>/results/NEWMAN-RESULTS-RUN-###.md` o JSON de Newman
- [ ] Ejecución de colección completada:
  - Newman ejecutado contra ambiente target (dev/staging/test)
  - Resultados capturados: passed/failed/skipped por test
  - Logs: errores, tiempos de respuesta, traceability
- [ ] Validación de artefactos:
  - Archivo Postman.json en `codebase/<microservice>/tests/functional/Postman.json`
  - Archivo de resultados en `testing/<microservice>/results/`
  - Metadatos: run_id, timestamp, actor, ambiente

**Resultado técnico:** `READY` si ejecución exitosa y artefactos en lugar; `CONDITIONAL` si hay fallos conocidos documentados; `NOT_READY` si ejecución crítica falló.

**Decisión Requerida:**
- [ ] Revisor: QA lead o DevOps engineer
- [ ] Verifica: suite ejecutó, resultados válidos, artefactos en lugar
- [ ] Decisión final: Suite lista para CI/CD o próxima fase
- [ ] Actor: `human:qa-lead` o `human:devops`
- [ ] Decisión: `APPROVED` si cierre de run; `BLOCKED` si requiere re-ejecución

**Efecto:** Cierre del run. Documentos pasan a `stable` si decision es APPROVED.

---

## Criterios Globales

### HIL (Human-in-the-Loop)
- **Sin auto-aprobación:** Cada gate requiere decisión humana explícita (`approve-gate` command).
- **Trazabilidad:** `human:<id>` declarado en YAML; no autentica (es declaración del CLI/interface).
- **Evidencia:** Referencia a documento, ticket, o justificación inline explícita.

### OKF-001 Compliance
- **Validación:** Cada documento debe pasar `python scripts/validate_okf.py <documento.md>`
- **Versión:** `STD-OKF-001-v0.4.0-stable`
- **Status:** `draft` (producción) → `review` (gate proposal) → `approved` (decisión HIL)

### Bloqueos
- Task no comienza si gate anterior no es `APPROVED`
- Gates dependen: G1 requiere G0, G2 requiere G1, etc. (lineal, excepto si escenario omite tasks)
- Omisión explícita: Si scenario omite task, marcar gate con `omitted: {}` en plan; no bloquea siguiente

### Re-aperturas
- Si gate se rechaza (BLOCKED), task se re-ejecuta
- Run puede re-proponer gate tras correcciones
- Historial de propuestas y decisiones queda en `gates.yaml` (todos los eventos)
