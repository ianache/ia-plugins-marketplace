# Homologación del core: primer lote Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que postman-test-automation, infra-architecture-design, mobile-application-design, web-platform-design y ux-ui-design usen `iap_kbm_core` y produzcan runs con el mismo formato.

**Architecture:** Cada `workflow.py` deja de tener motor propio y declara un `SPEC` que entrega al core. El core escribe `.iap_kbm/<plugin>/runs/<run-id>/`. Solo se porta al paquete lo que falte para este lote.

**Tech Stack:** Python 3, PyYAML, pytest, paquete `iap_kbm_core` (plugins/scripts/iap_kbm_core).

**Spec:** docs/superpowers/specs/2026-12-29-homologacion-core-design.md

## Global Constraints

- Versión del core: 0.5.0 en todos los `workflow.py` (`_CORE_VERSION`). Si la tarea 2 sube la versión, se actualizan todos los pins en el mismo cambio.
- El core se carga con `core_bootstrap` (ruta local primero, rueda instalada si no).
- Run en `.iap_kbm/<plugin>/runs/<run-id>/`, con `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl`, `tasks/`, `gates/`.
- Ninguna aprobación se registra sin `human:<id>`. El core no autentica identidades.
- No hay commits hasta que el usuario lo pida. Los pasos de "checkpoint" son revisiones locales.

## Review Focus

1. Run existente de postman (`sesionusuario-brownfield-20261212`) en formato legacy `family-a`: debe leerse y migrarse, no perderse.
2. `workflow.py` ejecutado desde otra carpeta: `--workspace` por defecto `.` debe resolver igual.
3. Plugin en un equipo sin el paquete instalado y sin red: el bootstrap debe fallar con un mensaje claro, no con un traceback.
4. Migración de un run con gates ya aprobados: el hash de los documentos no debe cambiar y no debe aparecer deriva falsa.
5. `web-platform-design` con `state.json`: un run antiguo debe seguir siendo legible o quedar marcado como no migrable, sin sobrescribirse.

## Tasks

### Task 0: Mapa de tareas y runs existentes

**Files:**
- Read: `*/scripts/workflow.py` de los cinco plugins, `assets/pathmap.json` de cada uno

- [ ] **Step 1: Listar por plugin tareas, gates y escenarios** según sus diccionarios (`SKILLS`, `GATES`, `SCENARIOS` o equivalentes) y anotarlo en `docs/superpowers/plans/mapa-primer-lote.md`.
- [ ] **Step 2: Listar runs existentes** bajo `orchestrator_root` de cada plugin y bajo `.iap_kbm/`. Si hay runs, la tarea de migración de ese plugin incluye su prueba.
- [ ] **Step 3: Revisión local** del mapa. Sin commit.

### Task 1: Pruebas de paridad del core

**Files:**
- Create: `plugins/scripts/iap_kbm_core/tests/test_parity_gates.py`

**Interfaces:**
- Consumes: `iap_kbm_core.run_core.main(spec, argv)`
- Produces: casos que fallan si el core pierde `waived-upstream` o la evidencia por ruta de gate

- [ ] **Step 1: Escribir las pruebas** `test_waived_upstream_blocks_promotion` y `test_gate_evidence_path_is_stable`, con un run temporal de dos tareas.
- [ ] **Step 2: Ejecutar** `pytest plugins/scripts/iap_kbm_core/tests/test_parity_gates.py -v`. Esperado: FAIL en las dos pruebas (el paquete no las tiene).
- [ ] **Step 3: Anotar el resultado** en el mapa. Sin commit.

### Task 2: Portar lo que falta al paquete (condicional)

Solo si un plugin del lote usa `waived-upstream` o `gate-evidence-path`. Si ninguno lo usa, esta tarea se omite y se anota.

**Files:**
- Modify: `plugins/scripts/iap_kbm_core/iap_kbm_core/run_core.py`
- Modify: `plugins/scripts/iap_kbm_core/pyproject.toml` (versión 0.6.0)
- Modify: los `workflow.py` que fijan `_CORE_VERSION`

**Interfaces:**
- Produces: `approve-gate` que rechaza `waived-upstream` sin decisión humana; `gate-evidence-path` que devuelve la ruta de evidencia de un gate

- [ ] **Step 1: Ejecutar las pruebas de la tarea 1** y confirmar que fallan.
- [ ] **Step 2: Portar la lógica mínima** que haga pasar cada prueba. Sin reescribir `run_core`.
- [ ] **Step 3: Ejecutar** `pytest plugins/scripts/iap_kbm_core -v`. Esperado: PASS en todo.

### Task 3: Migrar postman-test-automation

**Files:**
- Modify: `plugins/postman-test-automation/scripts/workflow.py`
- Delete: `plugins/postman-test-automation/scripts/run_core.py` (tras confirmar que nada más lo importa)
- Test: `plugins/postman-test-automation/tests/test_homologacion.py`

**Interfaces:**
- Consumes: `iap_kbm_core.run_core.main(SPEC)`; `legacy: 'family-a'` para el run existente
- Produces: `SPEC` con `plugin`, `plugin_version`, `orchestrator_root`, `build_plan`, `legacy`

- [ ] **Step 1: Escribir la prueba** `test_existing_run_migrates_to_common_format` con el run `sesionusuario-brownfield-20261212`: tras `migrate-run`, existen `run.yaml` con `schema_version` y `ledger.yaml`.
- [ ] **Step 2: Ejecutar y ver que falla.**
- [ ] **Step 3: Cambiar** `import run_core` por `from iap_kbm_core import run_core` con `core_bootstrap`, y declarar `SPEC`.
- [ ] **Step 4: Ejecutar** la prueba y `pytest plugins/postman-test-automation -v`. Esperado: PASS.
- [ ] **Step 5: Revisión local.** Sin commit.

### Task 4: Migrar infra-architecture-design

**Files:**
- Modify: `plugins/infra-architecture-design/skills/infrastructure-orchestrator/scripts/workflow.py`
- Test: `plugins/infra-architecture-design/tests/test_homologacion.py`

**Interfaces:**
- Consumes: `SPEC` según el mapa de la tarea 0
- Produces: `init` con formato común, sin el código OKF duplicado

- [ ] **Step 1: Escribir la prueba** `test_init_produces_common_run_files` en un workspace temporal: los archivos del run son el conjunto de la sección Global Constraints.
- [ ] **Step 2: Ejecutar y ver que falla.**
- [ ] **Step 3: Sustituir** el motor propio por `SPEC`, con los gates y tareas del mapa.
- [ ] **Step 4: Ejecutar** la prueba y `pytest plugins/infra-architecture-design -v`. Esperado: PASS.
- [ ] **Step 5: Revisión local.** Sin commit.

### Task 5: Migrar mobile-application-design

Mismo patrón que la tarea 4, sobre `plugins/mobile-application-design/scripts/workflow.py`.

**Files:**
- Modify: `plugins/mobile-application-design/scripts/workflow.py`
- Test: `plugins/mobile-application-design/tests/test_homologacion.py`

- [ ] **Step 1: Escribir la prueba** `test_init_produces_common_run_files`.
- [ ] **Step 2: Ejecutar y ver que falla.**
- [ ] **Step 3: Declarar `SPEC`** con las tareas del mapa.
- [ ] **Step 4: Ejecutar** la prueba y `pytest plugins/mobile-application-design -v`. Esperado: PASS.
- [ ] **Step 5: Revisión local.** Sin commit.

### Task 6: Migrar ux-ui-design

Mismo patrón, sobre `plugins/ux-ui-design/scripts/workflow.py`. Gates G0 a G6 según el mapa.

**Files:**
- Modify: `plugins/ux-ui-design/scripts/workflow.py`
- Test: `plugins/ux-ui-design/tests/test_homologacion.py`

- [ ] **Step 1: Escribir la prueba** `test_init_produces_common_run_files`.
- [ ] **Step 2: Ejecutar y ver que falla.**
- [ ] **Step 3: Declarar `SPEC`.**
- [ ] **Step 4: Ejecutar** la prueba y `pytest plugins/ux-ui-design -v`. Esperado: PASS.
- [ ] **Step 5: Revisión local.** Sin commit.

### Task 7: Migrar web-platform-design

Este plugin no usa el formato del core: escribe `state.json` y `scope-manifest.yaml` en `design/web/<run-id>`. Antes de migrar hay que decidir qué hacer con un run antiguo (`Review Focus` 5).

**Files:**
- Modify: `plugins/web-platform-design/scripts/workflow.py`
- Test: `plugins/web-platform-design/tests/test_homologacion.py`

- [ ] **Step 1: Comprobar en la tarea 0** si hay runs con `state.json`. Si los hay, escribir la prueba de no sobrescritura y de marcado como no migrable.
- [ ] **Step 2: Escribir la prueba** `test_init_produces_common_run_files`.
- [ ] **Step 3: Ejecutar y ver que falla.**
- [ ] **Step 4: Reemplazar** `state.json` por el formato del core, con `SPEC` y los seis gates del mapa.
- [ ] **Step 5: Ejecutar** las pruebas y `pytest plugins/web-platform-design -v`. Esperado: PASS.
- [ ] **Step 6: Revisión local.** Sin commit.

### Task 8: Prueba de formato común en el lote

**Files:**
- Create: `plugins/scripts/tests/test_run_format_common.py`

**Interfaces:**
- Consumes: los cinco `workflow.py` del lote
- Produces: falla si un run de cualquiera de ellos tiene otro conjunto de archivos o un `schema_version` distinto

- [ ] **Step 1: Escribir la prueba** que hace `init` en un workspace temporal para cada plugin y compara el conjunto de archivos.
- [ ] **Step 2: Ejecutar** `pytest plugins/scripts/tests/test_run_format_common.py -v`. Esperado: PASS en los cinco.
- [ ] **Step 3: Revisión local.** Sin commit.

## Verificación final

- [ ] `pytest plugins/scripts/iap_kbm_core -v` pasa.
- [ ] `pytest` en cada uno de los cinco plugins pasa.
- [ ] La prueba de formato común (tarea 8) pasa.
- [ ] El run existente de postman se migra sin pérdida (tarea 3).

## Condiciones de parada

- Un test de paridad revela un comportamiento que el paquete hace distinto y no está en el diseño → detenerse y preguntar.
- Un run existente no se puede migrar sin perder datos → detenerse; no sobrescribir.
- Una prueba que ya pasaba deja de pasar y la causa no es el cambio de esta tarea → detenerse.
