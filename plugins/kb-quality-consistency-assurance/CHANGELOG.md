# Changelog - kb-quality-consistency-assurance

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [0.11.0] - 2026-12-21

### Añadido

- `kb-question-resolver` acepta un registro KQ (STD-KQ-001) como entrada: `question.yaml` y `source_manifest.yaml` se derivan con `python -m iap_kbm_core.kq to-question` (requiere `iap-kbm-core` 0.5.0) y `question.yaml` admite `kq_ref`.
- El modo `question-response` del orquestador valida el KQ, registra la respuesta y la disposición humana, lo publica como issue de la KB y verifica su cierre. Skills: `kb-question-resolver` 0.4.0 → 0.5.0, `kb-quality-orchestrator` 0.5.0 → 0.6.0.

## [0.10.2] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.10.1] - 2026-12-13

### Corregido

- Manifiesto de Codex igualado a la versión del plugin (0.10.1).

## [0.10.0] - 2026-12-12

### Cambiado

- **Mod renaming**: unificado el nombre del Mod de `/workflow-status` → consolidado bajo identidad única `workflow-status`. Eliminado handler duplicado de `/run-plan`; archivos `run-plan.d.ts`, `run-plan.test.mjs` y `run-plan.yaml` renombrados a sus equivalentes `workflow-status.*`. Actualizado plugin.json, SKILL.md y referencias en scripts.
- **Comando `/run-plan`**: eliminado en favor de `/workflow-status`, que ahora es el único punto de entrada.

## [0.9.1] - 2026-12-12

### Corregido

- Comando `/workflow-status`: agregado handler de `command.run` que faltaba. El comando estaba registrado pero no respondía; ahora abre el panel con el estado del workflow como se esperaba.

## [0.9.0] - 2026-12-10

### Añadido

- **kb-ci-cd-initializer**: filtrado de carpetas en scripts de validación. Los scripts generados (`ci-check-drift.py`, `.gitlab/scripts/check-drift.py`) ahora excluyen la carpeta `codebase` (código fuente en monorepo) y solo analizan carpetas KB: `business`, `architecture`, `requirements`, `textins`, `design`. Garantiza que validación OKF se ejecute solo sobre Knowledge Base, no sobre código fuente.

## [0.8.0] - 2026-12-09

### Añadido

- `/run-plan` muestra una fila `tokens used` por tarea: entrada + salida de `tasks/<id>/usage.yaml`. Ese fichero lo escribe run_core al cerrar la tarea (`DONE`); si no existe, la fila muestra `—`. Debajo, una línea por modelo y esfuerzo (`by_model`). Las lecturas y escrituras de caché no se suman.

## [0.7.0] - 2026-12-08

### Añadido

- `/run-plan` muestra por tarea la fecha y hora de inicio y de fin, la duración y el número de ejecuciones, tomados de `ledger.yaml` (`first_started_at`, `finished_at`, `execution_count`). La duración de una tarea en curso avanza en cada sondeo.

### Cambiado

- `/run-plan` muestra el run en curso de cualquier plugin, no solo de qa-design: lee `.iap_kbm/<plugin>/runs/<run-id>/` (STD-RUN-001: `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`). Acepta `/run-plan <plugin>/<run-id>` o `/run-plan <run-id>`. Las tareas muestran `READY` cuando sus dependencias y gates están cumplidos, y los gates muestran su estado.
- Lector YAML propio (`hooks/run-plan/yaml.js`) para la salida de PyYAML, sin dependencias. Contrato actualizado en `types/run-plan.d.ts`.

### Corregido

- Carga del módulo `/run-plan`: el módulo ya no pasa el objeto `$.fs` como valor; las llamadas a `$.fs` van dentro de funciones.

## [0.6.0] - 2026-12-08

### Añadido

- Comando `/run-plan [id-del-run]` y panel «Plan del run» (`hooks/run-plan/`): tareas, estado, skill, gate y dependencias del run de qa-design en curso (`.iap_kbm/qa-design/runs/`), actualizado cada 2 s desde que se usa el comando. No se abre al iniciar sesión. Los hooks, comandos y skills existentes no cambian; el único añadido en `hooks/register.js` es el registro de `/run-plan` en su `session.start` y la llamada a `registerRunPlan`. Contrato de estado en `types/run-plan.d.ts`.

### Corregido

- Ruta de runs del panel `/run-plan`: `.comsatel/` → `.iap_kbm/`. Pendiente: el panel sigue sin coincidir con el formato de runs de este plugin (`.iap_kbm/kb-quality-consistency-assurance/runs/<run_id>/`), así que no muestra runs de kb-qca todavía.

## [0.5.0] - 2026-11-28

### Añadido

- Promoción a `status: stable` al aprobar el gate (actor `human:`) y reapertura a `draft`; `x-condition` queda en `null` al promover.

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.

## [0.4.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills con cambios, versión MINOR: kb-change-impact-analyzer, kb-cross-artifact-reviewer, kb-quality-orchestrator, kb-quality-reporter, kb-question-resolver, kb-reference-validator, kb-semantic-reviewer, kb-structure-validator.

## [0.3.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: kb-question-resolver 0.1.0→0.2.0, kb-semantic-reviewer 0.1.0→0.2.0, kb-change-impact-analyzer 0.1.0→0.2.0, kb-quality-reporter 0.1.0→0.2.0, kb-quality-orchestrator 0.2.0→0.3.0, kb-structure-validator 0.1.0→0.2.0, kb-reference-validator 0.1.0→0.2.0, kb-cross-artifact-reviewer 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.2.0] - 2026-11-28

### Added

- Skill `kb-question-resolver` (0.1.0): responde preguntas del agente explorando la KB, propone respuestas candidatas y evalúa el impacto de la decisión HIL antes de aplicarla. Solo lectura; la aplicación queda en el orquestador tras aprobación humana.
- Modo `question-response` en `kb-quality-orchestrator` (0.1.0 → 0.2.0), con pausas HIL 1 y HIL 2 y G5 como gate de impacto.
- Pruebas de contrato `tests/test_kb_question_resolver.py`.

### Cambiado

- `tests/test_mod_patterns.py`: el conteo de skills pasa de 7 a 8.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
