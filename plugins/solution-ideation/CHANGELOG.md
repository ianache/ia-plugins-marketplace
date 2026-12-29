# Changelog - solution-ideation

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.8.1] - 2026-12-21

### Cambiado

- El workflow fija `iap-kbm-core` 0.5.0, que añade el registro de consultas KQ (`python -m iap_kbm_core.kq`, STD-KQ-001). Sin cambios en el ciclo del run. Skills: `solution-ideation-orchestrator` 0.8.0 → 0.8.1.

## [0.8.0] - 2026-12-21

### Cambiado

- El workflow usa `iap-kbm-core` 0.4.0: los runs registran la procedencia Git (`meta.git` y `decision.git`) y guardan `workspace_root: "."` con evidencias relativas al workspace. Skills: `solution-ideation-orchestrator` 0.7.1 → 0.8.0.

## [0.7.2] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.7.1] - 2026-12-12

### Cambiado

- Núcleo STD-RUN-001 movido al paquete `iap-kbm-core` (tag `core-v0.2.0`). El workflow importa el paquete y lo instala la primera vez si falta; se elimina la copia local de `run_core.py`. Sin cambios de comportamiento del CLI. Skill `solution-ideation-orchestrator` 0.7.1.

## [0.7.0] - 2026-12-09

### Añadido

- `run_core.py` (STD-RUN-001): comando `usage` con tokens y duración por tarea, medidos también al cerrar la tarea (`DONE`), con desglose por modelo y esfuerzo (`by_model`). Lee el transcript de la sesión de Claude Code enlazada a la tarea, suma el uso de sus mensajes entre `first_started_at` y `finished_at` (o ahora, si sigue abierta), sin contar dos veces los mensajes repetidos, y escribe `tasks/<id>/usage.yaml`. Sin sesión o sin transcript, registra el motivo en lugar de cifras.

## [0.6.0] - 2026-12-05

### Añadido

- `run_core.py` (STD-RUN-001): cada tarea registra `first_started_at` (primera ejecución), `execution_count` (número de veces que se ha iniciado) y `finished_at` (al alcanzar `DONE` o `SKIPPED`; se borra si la tarea se reabre). Las tareas de runs ya existentes arrancan con `execution_count: 0`.

## [0.5.2] - 2026-12-05

### Corregido

- `run_core.py` (STD-RUN-001): al cerrarse el run (todas las tareas DONE/SKIPPED y gates APPROVED/OMITTED), `run.yaml` pasa a `DONE`; una reapertura lo devuelve a `IN_PROGRESS`. Antes quedaba `IN_PROGRESS` para siempre.

## [0.5.1] - 2026-12-05

### Corregido

- `run_core.py` (STD-RUN-001): reiniciar una tarea `BLOCKED` o `FAILED` sin sesión en el entorno conserva la sesión vinculada en lugar de borrarla. Si el comando se ejecuta desde una sesión de Claude Code, esa sesión sustituye a la anterior.

## [0.5.0] - 2026-12-05

### Cambiado

- `scripts/run_core.py` (copia de `plugins/scripts/run_core.py`): la sesión de Claude Code que ejecuta una tarea `IN_PROGRESS` se vincula sola en el primer comando del workflow que la trate (`--task`, o `submit-result`) si la tarea aún no tiene sesión. Las acciones del visor no se enlazan.

## [0.4.0] - 2026-12-05

### Añadido

- Núcleo común STD-RUN-001 en `skills/solution-ideation-orchestrator/scripts/` (`run_core.py`, copia de `plugins/scripts/run_core.py`) y `workflow.py` con escenarios `greenfield`, `brownfield`, `evolution` e `isolated` (este último omite G6 y exige `--justification`).
- Prueba `tests/test_workflow.py` del flujo init → plan.

### Cambiado

- Formato operativo JSON → YAML (cambio incompatible, ROMPE_COMPATIBILIDAD; versión MINOR por estar en 0.y.z): `execution-plan.json`, `state.json` y `gate-register.json` se sustituyen por `run.yaml`, `plan.yaml`, `ledger.yaml` y `gates.yaml`; `handoff.json` → `handoff.yaml`; `gate-evidence.json` → `gate-evidence.yaml` en los seis skills y el orquestador; ejemplos `sample-input/output.json` → `.yaml`.
- Booleanos `approved` sustituidos por estados STD-RUN-001: la evidencia de skill usa `gate_status: PENDING`; solo `approve-gate` pasa un gate a `APPROVED`.
- Plantilla `execution-plan.json` retirada: el plan lo genera `workflow.py init`.
- Pruebas de estructura: validan YAML operativo y mantienen JSON solo para manifiestos y `pathmap.json`.
- Estándar de runs: STD-RUN-001 v0.1.0 (draft). Los manifiestos `plugin.json` y `pathmap.json` permanecen en JSON.
- Skills con cambios, versión MINOR: creative-concept-explorer, innovation-experiment-designer, innovation-opportunity-scout, innovation-requirements-handoff, problem-framing-researcher, solution-concept-architect y solution-ideation-orchestrator, 0.3.0→0.4.0.

### Corregido

- Referencia a una ruta obsoleta `comsatel/` en `creative-concept-explorer`: ahora `.iap_kbm/solution-ideation/runs/<run-id>/`.

### Notas

- Los runs existentes con JSON en `.iap_kbm/solution-ideation/runs/` no se migran: el SPEC no declara adaptador legacy, así que `migrate-run` no los acepta. Reiniciarlos con `init` o migrarlos a mano.

## [0.3.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: creative-concept-explorer 0.2.0→0.3.0, innovation-experiment-designer 0.2.0→0.3.0, innovation-opportunity-scout 0.2.0→0.3.0, innovation-requirements-handoff 0.2.0→0.3.0, problem-framing-researcher 0.2.0→0.3.0, solution-concept-architect 0.2.0→0.3.0, solution-ideation-orchestrator 0.2.0→0.3.0.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: innovation-opportunity-scout 0.1.0→0.2.0, solution-ideation-orchestrator 0.1.0→0.2.0, solution-concept-architect 0.1.0→0.2.0, innovation-experiment-designer 0.1.0→0.2.0, creative-concept-explorer 0.1.0→0.2.0, innovation-requirements-handoff 0.1.0→0.2.0, problem-framing-researcher 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
