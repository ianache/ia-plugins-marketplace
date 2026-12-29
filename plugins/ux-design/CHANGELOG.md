# Changelog - ux-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.11.1] - 2026-12-21

### Cambiado

- El workflow fija `iap-kbm-core` 0.5.0, que añade el registro de consultas KQ (`python -m iap_kbm_core.kq`, STD-KQ-001). Sin cambios en el ciclo del run.

## [0.11.0] - 2026-12-21

### Cambiado

- El workflow usa `iap-kbm-core` 0.4.0: los runs registran la procedencia Git (`meta.git` y `decision.git`) y guardan `workspace_root: "."` con evidencias relativas al workspace.

## [0.10.3] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.10.2] - 2026-12-21

### Corregido

- `accessibility-reviewer` 0.2.0 → 0.2.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `figma-design-validator` 0.2.0 → 0.2.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `ui-spec-writer` 0.2.0 → 0.2.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `user-flow-designer` 0.2.0 → 0.2.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `ux-development-handoff` 0.2.0 → 0.2.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `ux-requirements-analyzer` 0.2.0 → 0.2.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `ux-ui-orchestrator` 0.3.0 → 0.3.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).

## [0.10.1] - 2026-12-12

### Cambiado

- Núcleo STD-RUN-001 movido al paquete `iap-kbm-core` (tag `core-v0.2.0`). El workflow importa el paquete y lo instala la primera vez si falta; se elimina la copia local de `run_core.py`. Sin cambios de comportamiento del CLI.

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

- **ROMPE_COMPATIBILIDAD (STD-RUN-001 v0.1.0):** el run del orchestrator pasa al layout unificado y todo en YAML (`run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl`, `tasks/<Tx>/{result.yaml,evidence/}`, `gates/<Gx>/{proposal.yaml,decision.yaml,evidence/}`) sobre el núcleo común `run_core.py`.
- CLI unificada: `init|status|check|start|review|complete|update|submit-result|propose-gate|approve-gate|reopen-gate|reopen-task|accept-risk|migrate-run` con `--workspace` y `--run-id`; un gate solo se aprueba con sus tareas `DONE` y una propuesta READY.
- Evidencia copiada al run con sha256; estados de tarea y gate unificados.

### Añadido

- `migrate-run`: convierte runs en el formato anterior al layout STD-RUN-001.
- Rutas de los payloads operativos del run declaradas en `assets/pathmap.json`.
- Pruebas del flujo completo del orchestrator (`plugins/scripts/test_family_bd.py`).

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: ux-ui-orchestrator 0.2.0→0.3.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills con cambios, versión MINOR: accessibility-reviewer, figma-design-validator, stitch-ui-generator, ui-spec-writer, user-flow-designer, ux-development-handoff, ux-requirements-analyzer.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: stitch-ui-generator 0.1.0→0.2.0, ux-ui-orchestrator 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
