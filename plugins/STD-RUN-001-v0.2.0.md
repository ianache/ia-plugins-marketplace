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
**Nueva:** Sección 3.2 — Trazabilidad y Citas `[^id]`
**Actualizada:** Sección 5 — Validaciones en transiciones (`complete`, `propose-gate`, `approve-gate`, `check --ci`)

## 2. Principios (sin cambios)

- Todo registro operativo es **YAML** (PyYAML). Única excepción: `events.jsonl` (log append-only).
- Un run se identifica por `<orchestrator_root>/<run-id>/`; `orchestrator_root` sale del `pathmap.json` del plugin.
- La implementación común vive en `plugins/scripts/run_core.py` y se **copia** a cada plugin.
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

### 3.2. Citas y Trazabilidad `[^id]`

Cada documento OKF que declara `sources[]` DEBE **citar** al menos una fuente en su cuerpo usando `[^id]`.

Reglas:
- `[^id]` en cuerpo → `id` DEBE existir en `sources[].id`
- En modo `--strict-kb`: cada `sources[].id` declarado DEBE ser citado en cuerpo (no "basura")
- En modo `--publication` (antes de merge a main): `verified[]` NO vacío (quién lo revisó)

**Referencias a Fuentes Externas:**
- `resource: <archivo>` DEBE apuntar a un archivo `stable` en el workspace
- Si apunta a `draft` o no existe, `approve-gate` bloquea promoción

## 4. Estructura del run (sin cambios)

```
<orchestrator_root>/<run-id>/
  run.yaml          manifiesto
  plan.yaml         grafo de tareas y gates
  ledger.yaml       estado + historial
  gates.yaml        registro de gates + artifacts aprobados
  events.jsonl      log append-only
  tasks/<Tx>/result.yaml
  tasks/<Tx>/evidence/
  gates/<Gx>/decision.yaml
```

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
2. Todas las referencias en `sources[]` apuntan a `status: stable`
3. `[^id]` citas verificadas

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
| 0.2.0 | draft | Gobernanza epistémica: bloqueos `x-condition`, validación de citas `[^id]`, detección de drift SHA256, compuertas de calidad en transiciones |
| 0.1.0 | draft | Primera propuesta de estándar de run |
