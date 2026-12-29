# Changelog - project-management

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.11.1] - 2026-12-21

### Cambiado

- El workflow fija `iap-kbm-core` 0.5.0, que añade el registro de consultas KQ (`python -m iap_kbm_core.kq`, STD-KQ-001). Sin cambios en el ciclo del run. Skills: `mgt-delivery-orchestrator` 0.10.0 → 0.10.1.

## [0.11.0] - 2026-12-21

### Cambiado

- El workflow usa `iap-kbm-core` 0.4.0: los runs registran la procedencia Git (`meta.git` y `decision.git`) y guardan `workspace_root: "."` con evidencias relativas al workspace. Skills: `mgt-delivery-orchestrator` 0.9.1 → 0.10.0.

## [0.10.2] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.10.1] - 2026-12-12

### Cambiado

- Núcleo STD-RUN-001 movido al paquete `iap-kbm-core` (tag `core-v0.2.0`). El workflow importa el paquete y lo instala la primera vez si falta; se elimina la copia local de `run_core.py`. Sin cambios de comportamiento del CLI. Skill `mgt-delivery-orchestrator` 0.9.1.

## [0.10.0] - 2026-12-09

### Añadido

- `run_core.py` (STD-RUN-001): comando `usage` con tokens y duración por tarea, medidos también al cerrar la tarea (`DONE`), con desglose por modelo y esfuerzo (`by_model`). Lee el transcript de la sesión de Claude Code enlazada a la tarea, suma el uso de sus mensajes entre `first_started_at` y `finished_at` (o ahora, si sigue abierta), sin contar dos veces los mensajes repetidos, y escribe `tasks/<id>/usage.yaml`. Sin sesión o sin transcript, registra el motivo en lugar de cifras.

## [0.9.0] - 2026-12-05

### Añadido

- `run_core.py` (STD-RUN-001): cada tarea registra `first_started_at` (primera ejecución), `execution_count` (número de veces que se ha iniciado) y `finished_at` (al alcanzar `DONE` o `SKIPPED`; se borra si la tarea se reabre). Las tareas de runs ya existentes arrancan con `execution_count: 0`.

## [0.8.2] - 2026-12-05

### Corregido

- `run_core.py` (STD-RUN-001): al cerrarse el run (todas las tareas DONE/SKIPPED y gates APPROVED/OMITTED), `run.yaml` pasa a `DONE`; una reapertura lo devuelve a `IN_PROGRESS`. Antes quedaba `IN_PROGRESS` para siempre.

## [0.8.1] - 2026-12-05

### Corregido

- `run_core.py` (STD-RUN-001): reiniciar una tarea `BLOCKED` o `FAILED` sin sesión en el entorno conserva la sesión vinculada en lugar de borrarla. Si el comando se ejecuta desde una sesión de Claude Code, esa sesión sustituye a la anterior.

## [0.8.0] - 2026-12-05

### Cambiado

- `run_core.py` (STD-RUN-001): la sesión de Claude Code que ejecuta una tarea `IN_PROGRESS` se vincula sola en el primer comando del workflow que trate esa tarea (`--task`, o `submit-result`) si la tarea aún no tiene sesión. Las acciones del visor no se enlazan.

## [0.7.0] - 2026-12-05

### Cambiado

- `run_core.py` (STD-RUN-001): nuevo comando `attach-session --task <Tx>` que vincula la sesión de Claude Code que ejecuta una tarea `IN_PROGRESS`, sin cambiar su estado. El visor lo ofrece como acción «Vincular sesión» para copiar el comando.

## [0.6.0] - 2026-12-05

### Cambiado

- Sincronización de `run_core.py` (STD-RUN-001) con la fuente común: `start` registra la sesión de Claude Code que ejecuta la tarea (`claude_session` en el ledger), para que el visor muestre su log. Sin cambio de contrato.

## [0.5.0] - 2026-11-28

### Cambiado

- **ROMPE_COMPATIBILIDAD (STD-RUN-001 v0.1.0):** `scripts/workflow.py` pasa a ser un script delgado sobre el núcleo común `run_core.py`. Los registros del run se escriben en YAML (`run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `scope.yaml` opcional) y solo `events.jsonl` queda como log; sustituyen a `execution-plan.json`, `task-ledger.json` y `gate-register.json`.
- Layout unificado: `tasks/<Tx>/{result.yaml,evidence/}` y `gates/<Gx>/{proposal.yaml,decision.yaml,evidence/}`; la evidencia se copia al run con `sha256`.
- Estados unificados de tarea (PENDING, IN_PROGRESS, IN_REVIEW, DONE, BLOCKED, FAILED, SKIPPED) y de gate (PENDING, PROPOSED, APPROVED, OMITTED, REOPENED). `NEEDS_REVIEW` pasa a `IN_REVIEW` y `READY` es derivado.
- CLI: `transition` se divide en `start`, `review` y `complete`; `init` usa `--workspace` y `--run-id`. Se mantienen `approve-gate`, `reopen-gate`, `reopen-task`, `accept-risk`, `check` y `status`.
- Pruebas del ciclo del run reemplazadas por `plugins/scripts/test_family_a.py` (esquema, evidencia, orden de gates, ciclos, promoción a `stable`, reapertura y migración).
- Skill `mgt-delivery-orchestrator` 0.3.0→0.4.0.

### Añadido

- `migrate-run --workspace <raíz> --run-id <id>`: convierte in situ un run con registros JSON anteriores (los archivos originales se conservan en `legacy/` y se escribe `migration.yaml`).
- `check` detecta ciclos de gates y de dependencias y valida la versión de pathmap del run.

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: mgt-backlog-iteration-planner 0.3.0→0.4.0, mgt-charter-roadmap-planner 0.3.0→0.4.0, mgt-delivery-orchestrator 0.2.0→0.3.0, mgt-progress-reporting-analyst 0.3.0→0.4.0, mgt-release-closure-auditor 0.3.0→0.4.0, mgt-risk-change-controller 0.3.0→0.4.0, mgt-work-publisher-synchronizer 0.3.0→0.4.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills con cambios, versión MINOR: mgt-backlog-iteration-planner, mgt-charter-roadmap-planner, mgt-progress-reporting-analyst, mgt-release-closure-auditor, mgt-risk-change-controller, mgt-work-publisher-synchronizer.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: mgt-progress-reporting-analyst 0.1.0→0.2.0, mgt-charter-roadmap-planner 0.1.0→0.2.0, mgt-backlog-iteration-planner 0.1.0→0.2.0, mgt-release-closure-auditor 0.1.0→0.2.0, mgt-risk-change-controller 0.1.0→0.2.0, mgt-delivery-orchestrator 0.1.0→0.2.0, mgt-work-publisher-synchronizer 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
