---
type: STD
title: Estándar de ejecución de orquestadores (runs)
description: Contrato común de run para los orquestadores de los plugins COMSATEL: estructura, esquemas YAML, estados, evidencias, gates y pathmap.
id: STD-RUN-001
version: "0.1.0"
status: draft
owner: team:architecture
classification: internal
tags: [orquestador, run, gates, evidencias]
generated:
  by: process:standard-authoring
  at: "2026-11-28T10:40:00-05:00"
---
# STD-RUN-001 — Contrato de run de los orquestadores

Norma el **registro operativo** de un run (plan, ledger, gates, evidencias). Los **documentos entregables** siguen regidos por `STD-OKF-001`. Diseño de origen: `DISENO-estandar-orquestadores.md` (decisiones E1, E2 y E7 aprobadas; E3–E6 con el valor recomendado).

## 1. Principios

- Todo registro operativo es **YAML** (PyYAML). Única excepción: `events.jsonl` (log append-only, una línea JSON por evento).
- Un run se identifica por `<orchestrator_root>/<run-id>/`; `orchestrator_root` sale del `pathmap.json` del plugin.
- La implementación común vive en `plugins/scripts/run_core.py` y se **copia** a cada plugin con `plugins/scripts/sync_core.py`. Las copias no se editan a mano.
- Cada plugin declara solo su grafo (tareas, gates, dependencias, salidas) y las particularidades de su `init`.
- Fechas en ISO 8601 con offset. Actores: `human:<id>`, `team:<id>`, `process:<id>`. Solo `human:` decide gates.

## 2. Estructura del run

```
<orchestrator_root>/<run-id>/
  run.yaml          manifiesto
  plan.yaml         grafo de tareas y gates (inmutable salvo revisión)
  ledger.yaml       estado de cada tarea e historial
  gates.yaml        registro de gates
  scope.yaml        manifiesto de alcance (opcional)
  events.jsonl      log append-only
  tasks/<Tx>/result.yaml
  tasks/<Tx>/evidence/      archivos de evidencia (copiados, con sha256)
  gates/<Gx>/proposal.yaml  propuesta (si el gate la exige)
  gates/<Gx>/decision.yaml  decisión humana
  gates/<Gx>/evidence/      evidencia de la decisión
```

Los entregables (documentos OKF) no se guardan en el run: van a la ubicación que declara el `pathmap.json` (§6).

## 3. Esquemas

`run.yaml`: `schema_version`, `run_id`, `plugin`, `plugin_version`, `pathmap_version`, `workspace_root`, `created_at`, `status` (`IN_PROGRESS`|`CLOSED`) y `meta` (modo, escenario u otros datos propios del plugin).

`plan.yaml`: `schema_version`, `run_id`, `revision`, `tasks[]` y `gates[]`.
- Tarea: `id`, `skill`, `gate` (gate que la cierra), `depends_on[]` (tareas), `requires_gates[]` (gates aprobados antes de iniciar), `outputs[]` = `{type, path}` (`type` OKF y carpeta o archivo según el pathmap).
- Gate: `id`, `title`, `after[]` (tareas que deben estar `DONE`), `requires[]` (gates previos), `proposal` (`required`|`optional`), `omitted` (opcional, con `justification`).

`ledger.yaml`: `tasks.<Tx>` = `{status, execution_id, evidence[], at_risk, updated_at}` y `history[]` = `{task, from, to, at, actor, reason}`.
- `evidence[]` = `{path, sha256}` con `path` relativo al run (`tasks/<Tx>/evidence/...`).

`gates.yaml`: `<Gx>` = `{status, proposal, decision, artifacts[], at_risk, risk_accepted, reopened}`.
- `decision` = `{actor, evidence, at}`; `artifacts[]` = `{path, sha256}` de los documentos promovidos a `stable`.

## 4. Estados

- **Tarea:** `PENDING`, `IN_PROGRESS`, `IN_REVIEW`, `DONE`, `BLOCKED`, `FAILED`, `SKIPPED`. `READY` no se almacena: se deriva (dependencias `DONE` y `requires_gates` aprobados) y lo informa `status`. `DONE`, `SKIPPED` son finales salvo `reopen-task`.
- **Gate:** `PENDING`, `PROPOSED`, `APPROVED`, `OMITTED`, `REOPENED` (pendiente de nueva decisión tras reabrirse; se trata como `PENDING`).
- Siempre en mayúsculas; no hay booleanos `approved`.

## 5. Evidencias y gates

- La evidencia de una tarea se **copia** a `tasks/<Tx>/evidence/` y se registra con `sha256`; se rechazan rutas inexistentes, vacías o fuera del workspace. `complete` exige al menos una evidencia.
- `approve-gate` exige: actor `human:<id>`, referencia de decisión no vacía, gates `requires` aprobados u omitidos, tareas `after` en `DONE` y, si `proposal: required`, una propuesta `READY` vigente.
- La aprobación promueve a `status: stable` los documentos OKF del gate y deja `x-condition` en `null` (`STD-OKF-001` v0.4.0). Un documento editado tras la aprobación vuelve a `draft` y reabre su gate.
- `reopen-gate` y `reopen-task` (solo `human:`, con motivo) devuelven a `draft` los documentos afectados y marcan `at_risk` los gates y tareas posteriores; `accept-risk` (solo `human:`) lo resuelve sin reabrirlos.
- El script registra la declaración del actor; no autentica identidad.

## 6. Pathmap

Cada plugin con skills especializadas incluye `assets/pathmap.json` con:
- `orchestrator_root`;
- `document_types` (tipo OKF → carpeta) y/o `files` (archivo → `{type, skill}`).

**Todo documento que produzca una skill especializada debe tener su ubicación definida.** La prueba `plugins/scripts/test_pathmap_cubre_salidas.py` falla ante un tipo producido sin ubicación; las brechas conocidas figuran en su lista y solo pueden disminuir.

## 7. Comandos comunes

`init`, `status`, `check`, `start`, `complete`, `submit-result`, `update` (BLOCKED/FAILED/SKIPPED con motivo), `propose-gate`, `approve-gate`, `reopen-gate`, `reopen-task`, `accept-risk`. Opciones comunes: `--workspace`, `--run-id`. Cada plugin puede añadir comandos propios.

## Historial de versiones

| Versión | Estado | Registro |
|---|---|---|
| 0.1.0 | draft | Primera propuesta; pendiente de adopción por plugin (orden: núcleo → requirements-engineering, business-knowledge, project-management → ddd, microservice, ssp-closure, ux-design → architecture, mobile, ux-ui, data-modeling, web-platform, infra → orquestadores sin script) |
