---
type: STD
title: Estándar de ejecución de orquestadores (runs)
description: Contrato común de run para los orquestadores de los plugins COMSATEL con gobernanza epistémica (v0.2.0)
id: STD-RUN-001
version: "0.2.0"
status: draft
owner: team:architecture
classification: internal
tags: [orquestador, run, gates, evidencias, gobernanza-epistémica]
generated:
  by: process:standard-authoring
  at: "2026-12-09T20:49:00-05:00"
---
# STD-RUN-001 v0.2.0 — Contrato de run con Gobernanza Epistémica

Norma el **registro operativo** de un run (plan, ledger, gates, evidencias) bajo reglas de **bloqueo de promoción**, **validación de citas** y **detección de derivación post-aprobación**. Los **documentos entregables** siguen regidos por `STD-OKF-001` v0.4.0.

## 1. Cambios v0.1.0 → v0.2.0

**Nueva:** Sección 3.1 — Reglas Operativas de `x-condition`
**Nueva:** Sección 3.2 — Trazabilidad y Citas `corchete de apertura, circunflejo, ID y corchete de cierre`
**Actualizada:** Sección 5 — Validaciones en transiciones (`complete`, `propose-gate`, `approve-gate`, `check --ci`)

## 2. Principios (sin cambios)

- Los registros operativos canónicos son YAML (PyYAML); `events.jsonl` es el log append-only. Los journals JSON internos son temporales y no son entregables OKF.
- Un run se identifica por `<orchestrator_root>/<run-id>/`; `orchestrator_root` sale del `pathmap.json` del plugin.
- La implementación común es el paquete `iap-kbm-core` en `plugins/scripts/iap_kbm_core`. Los plugins consumen el core versionado mediante su CLI adaptador.
- Fechas ISO 8601 con offset. Actores: `human:<id>`, `team:<id>`, `process:<id>`.

## 3. Reglas Operativas de Gobernanza

### 3.1. Taxonomía de `x-condition` (STD-OKF-001 v0.4.0)

Cada documento OKF en estado `draft` PUEDE llevar `x-condition` que declara un **estado operativo**. Valores válidos en `draft`:
- `clean`: Sin problemas abiertos; listo para promover
- `has-assumptions`: Contiene supuestos sin evidencia (ir a `§5: approve-gate` para bloqueo)
- `incomplete`: Falta información; el skill DEBE detener emisión en lugar de emitir vacíos
- `conflict-detected`: Datos contradictorios entre fuentes
- `waived-upstream`: Línea base `stable` previa falta; gate de entrada lo propaga (CA-01.3)

En estado `stable` o `deprecated`, `x-condition` DEBE ser `null` o ausente (nunca `has-assumptions`, etc.).

**Bloqueo en `approve-gate`:** Un documento con `x-condition` bloqueante **NO se promueve a `stable`** salvo `force=True` con justificación humana registrada en `gates.yaml`.

### 3.2. Citas y Trazabilidad `corchete de apertura, circunflejo, ID y corchete de cierre`

Cada documento OKF que declara `sources[]` DEBE **citar** al menos una fuente en su cuerpo usando `corchete de apertura, circunflejo, ID y corchete de cierre`.

Reglas:
- `corchete de apertura, circunflejo, ID y corchete de cierre` en cuerpo → `id` DEBE existir en `sources[].id`
- En modo `--strict-kb`: cada `sources[].id` declarado DEBE ser citado en cuerpo (no "basura")
- En modo `--publication` (antes de merge a main): `verified[]` NO vacío (quién lo revisó)

**Referencias a Fuentes Externas:**
- `resource: <archivo>` DEBE apuntar a un archivo `stable` en el workspace
- Si apunta a `draft` o no existe, `approve-gate` bloquea promoción

## 4. Estructura del run

```
<orchestrator_root>/<run-id>/
  run.yaml          manifiesto
  plan.yaml         grafo de tareas y gates
  ledger.yaml       estado + historial
  gates.yaml        registro de gates + artifacts aprobados
  scope.yaml        alcance (si el plugin lo define)
  events.jsonl      log append-only
  tasks/<Tx>/result.yaml
  tasks/<Tx>/evidence/
  gates/<Gx>/decision.yaml
```

### 4.1. Contrato estructural (core 0.3.1)

La versión del esquema operativo permanece en `1.0.0`, independiente de la versión del paquete y de este estándar.

- `run.yaml`: mapa con `schema_version`, `run_id`, `plugin`, `plugin_version`, `pathmap_version`, `workspace_root`, `created_at`, `status` y `meta` (mapa). `workspace_root` vale `"."`: el workspace es la carpeta que contiene `.iap_kbm/` y no se guarda la ruta absoluta de la máquina; los runs anteriores pueden conservar una ruta absoluta. `meta.git` registra repositorio, rama y commit del workspace al crear el run. Las referencias a archivos del workspace (evidencias) se guardan relativas a él. Solo se admite adicionalmente `migrated_from`. Estados: IN_PROGRESS, DONE.
- `plan.yaml`: mapa con schema_version, run_id, revision (entero no negativo), tasks y gates (listas de mapas con IDs únicos). Las dependencias son listas; cada tarea declara gate y sus outputs, si existen, contienen type y path.
- `ledger.yaml`: mapa con schema_version, tasks (mapa indexado por ID) e history (lista). Estados: PENDING, IN_PROGRESS, IN_REVIEW, DONE, BLOCKED, FAILED, SKIPPED. Cada registro contiene evidence (lista).
- `gates.yaml`: mapa indexado por ID, con artifacts (lista) por gate. Estados: PENDING, PROPOSED, APPROVED, OMITTED, REOPENED.
- Los IDs de ledger y gates deben coincidir exactamente con el plan. El core valida los registros al abrir y guardar el run. READY es un estado derivado de visualización, no persistido.
- El orquestador usa el CLI para crear y modificar los registros; no los escribe directamente. Architecture Design dispone de set-scope para registrar fuentes antes de aprobar G0.

### 4.2. Observabilidad y lectura concurrente

El MOD workflow-status descubre runs bajo `.iap_kbm/<plugin>/runs/<run-id>/` y opera exclusivamente en lectura. Los cuatro registros canónicos son obligatorios; los errores de lectura o estructura se presentan con identidad del run, archivo y diagnóstico. Un run inválido no se presenta como válido.

El MOD comprueba ausencia de .state-journal.json y .approval-intent.json, compara dos lecturas de los registros y vuelve a comprobar los journals. Ante cambios o transacciones activas realiza hasta tres intentos por sondeo. Esta lectura optimista no garantiza aislamiento absoluto; el MOD no recupera journals ni bloquea al escritor.

Las métricas temporales se derivan de first_started_at, finished_at y execution_count del ledger. usage.yaml por tarea es opcional; ausencia de medición no significa cero tokens. Las métricas opcionales no forman parte del snapshot operativo.

## 5. Transiciones con Validaciones Estrictas (CA-03: RF-03)

### 5.1 `complete` (task → DONE)

**Antes de:** Cambiar tarea a `DONE`
**Validar:** Todos los `outputs[]` pasan `validate_okf(..., strict_kb=True)`
  - Si `x-condition: has-assumptions` → Tarea queda en `BLOCKED`, no DONE
  - Si vacíos/TBD detectados → Rechazo con lista de problemas

**Resultado:** `DONE` o `BLOCKED`

### 5.2 `propose-gate` (gate → PROPOSED)

**Antes de:** Marcar gate `PROPOSED`
**Validar:** Cada artefacto propuesto pasa `validate_okf(..., strict_kb=True)`

**Resultado:** `PROPOSED` o error

### 5.3 `approve-gate` (gate → APPROVED)

**Antes de:** Llamar `okf_promote()`
**Validar:**
1. `okf_check_promotable(ws, artifact, force=False)` para cada artifact
2. Todas las referencias en `sources[]` apuntan a `estado stable`
3. `corchete de apertura, circunflejo, ID y corchete de cierre` citas verificadas

**Si bloqueo:** Deja gate en `PROPOSED`, documenta razón en `gates.yaml`

**Resultado:** `APPROVED` + artifacts promocionados a `stable`

### 5.4 `check --ci` (Nuevo en v0.2.0)

**Entrada:** Workspace, `gates.yaml` con artifacts aprobados

**Detecta:**
1. Archivos `stable` cuyo SHA256 cambió (derivación post-aprobación) → `reopen-gate` requerido
2. Archivos `stable` que desaparecieron
3. Referencias rotas (apuntando a `draft` o inexistentes)

**Salida:** Reporte estruturado, exit code ≠ 0 si hay drift

**Uso en CI/CD:** `run_core.py check --ci --workspace . --fail-on-drift` → Bloquea merge si deriva detectada

## 6. Pathmap (sin cambios)

## 7. Comandos Comunes (actualizado)

`init`, `status`, `check [--ci]`, `start`, `complete`, `submit-result`, `update`, `propose-gate`, `approve-gate`, `reopen-gate`, `reopen-task`, `accept-risk`.

**Nuevo:** `check --ci --workspace <path> [--fail-on-drift]`

## Historial de Versiones

| Versión | Estado | Registro |
|---|---|---|
| 0.2.0 | draft | Aclaraciones de contrato operativo y observabilidad para core 0.3.1; Gobernanza epistémica: bloqueos `x-condition`, validación de citas `corchete de apertura, circunflejo, ID y corchete de cierre`, detección de drift SHA256, compuertas de calidad en transiciones |
| 0.1.0 | draft | Primera propuesta de estándar de run |
