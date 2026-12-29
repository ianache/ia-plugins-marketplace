# Changelog - architecture-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [0.13.1] - 2026-12-21

### Cambiado

- El workflow fija `iap-kbm-core` 0.5.0, que añade el registro de consultas KQ (`python -m iap_kbm_core.kq`, STD-KQ-001). Sin cambios en el ciclo del run.

## [0.13.0] - 2026-12-21

### Cambiado

- El workflow usa `iap-kbm-core` 0.4.0: los runs registran la procedencia Git (`meta.git` y `decision.git`) y guardan `workspace_root: "."` con evidencias relativas al workspace.

## [0.12.7] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.12.6] - 2026-12-21

### Corregido

- `architecture-asr-and-solution-designer` 0.4.0 → 0.4.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).
- `architecture-context-and-evidence-designer` 0.4.0 → 0.4.1: la referencia al estándar pasa a STD-OKF-001 v0.4.0-stable (citaba una versión inexistente).

## [0.12.5] - 2026-12-13

### Corregido

- Un gate con documentos `x-condition: waived-upstream` no podía aprobarse, lo que detenía el run pese a la excepción prevista en CA-04.3. `approve-gate --waive-upstream "<justificación>"` aprueba el gate sin promover esos documentos y registra la excepción (`iap-kbm-core` 0.3.4). G6 no la admite.
- `architecture-design-orchestrator` 0.5.2 documenta la excepción.

## [0.12.4] - 2026-12-13

### Corregido

- `--workspace` dentro de `.iap_kbm/` se rechaza antes de escribir nada, y el error de workspace inexistente indica usar la raíz del proyecto (`iap-kbm-core` 0.3.3). Evita runs anidados en `.iap_kbm/<nombre>/.iap_kbm/`.
- `architecture-design-orchestrator` 0.5.1: define qué es `<workspace>` y prohíbe crear carpetas para que un comando pase.

## [0.12.1] - 2026-12-12

### Cambiado

- Núcleo STD-RUN-001 movido al paquete `iap-kbm-core` (tag `core-v0.2.0`). El workflow importa el paquete y lo instala la primera vez si falta; se elimina la copia local de `run_core.py`. Sin cambios de comportamiento del CLI.

## [0.12.0] - 2026-12-09

### Añadido

- `run_core.py` (STD-RUN-001): comando `usage` con tokens y duración por tarea, medidos también al cerrar la tarea (`DONE`), con desglose por modelo y esfuerzo (`by_model`). Lee el transcript de la sesión de Claude Code enlazada a la tarea, suma el uso de sus mensajes entre `first_started_at` y `finished_at` (o ahora, si sigue abierta), sin contar dos veces los mensajes repetidos, y escribe `tasks/<id>/usage.yaml`. Sin sesión o sin transcript, registra el motivo en lugar de cifras.

## [0.11.0] - 2026-12-08

### Añadido

- `assets/templates/dasp.md`: sección `# Diagrama de arquitectura de la solución` con un diagrama Mermaid `flowchart` que usa los IDs `C-nn` de la tabla de componentes.

### Cambiado

- `architecture-decision-governor` 0.5.0: el diagrama de arquitectura en «Representación visual» pasa a ser obligatorio en todo ADR. La plantilla `okf-artifact.md` muestra el diagrama de contenedores con los elementos `E01`… del catálogo. La salida `Visual: no aplica — <motivo>` sigue admitida por el validador.

## [0.10.0] - 2026-12-08

### Añadido

- Pathmap 1.3.0: ubicaciones para `ACP` (`architecture/context/`), `ADH` (`architecture/handoffs/`), `CFR` (`architecture/conformance/`) y `GOV` (`architecture/governance/`), aprobadas por el usuario.
- `assets/pathmap.json` declara las salidas de cada skill en `skill_outputs`, como `output_files` en solution-ideation. Las tareas del plan de `workflow.py` rellenan `outputs` a partir de esa declaración.
- Plantillas compartidas `assets/templates/c4.md`, `seq.md` y `dasp.md`, con secciones fijas para que el contenido sea predecible.

### Cambiado

- Los SKILL.md declaran sus salidas OKF y su carpeta: contexto `ACP`, `C4`; ASR y solución `ASR`, `DASP`, `C4`, `SEQ`; decisiones `ADR`; conformidad `CFR`, `C4`; evolución `GOV`, `C4`; handoff `ADH`, `DASP`, `C4`, `SEQ`. Versión MINOR en los seis skills afectados.
- `workflow.py` valida que cada tipo declarado tenga carpeta en el pathmap.
- `workflow.py` ya no deja `outputs` vacío en las tareas del plan.

### Eliminado

- `RCP` de las salidas de `architecture-context-and-evidence-designer` y `architecture-development-handoff`: pertenece a Requirements Engineering y el pathmap prohíbe generarlo desde este plugin.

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

- **ROMPE_COMPATIBILIDAD:** el tipo `DSP` (Detailed Solution Proposal) pasa a `DASP` en pathmap, skills, plantillas y documentación, para no confundirlo con `DSP` (Development Scope Pack) del catálogo corporativo STD-OKF-001.
- `scripts/validate_okf.py` acepta `DASP`; `DSP` se conserva porque el catálogo lo define. Pendiente de decisión HIL: `sync_std --check` marca la lista de tipos distinta del maestro.

## [0.4.0] - 2026-11-28

### Cambiado

- **ROMPE_COMPATIBILIDAD (STD-RUN-001 v0.1.0):** el run pasa al layout unificado y todo en YAML (`run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `scope.yaml`, `events.jsonl`, `tasks/<Tx>/{result.yaml,evidence/}`, `gates/<Gx>/{proposal.yaml,decision.yaml,evidence/}`) sobre el núcleo común `run_core.py`.
- CLI unificada (`init|status|check|start|review|complete|update|submit-result|propose-gate|approve-gate|reopen-gate|reopen-task|accept-risk|migrate-run`, con `--workspace` y `--run-id`); `transition`, `--root` y los estados `READY`/`NEEDS_REVIEW` desaparecen (ahora `start`, `--workspace`, `IN_REVIEW`).
- Evidencia copiada al run con sha256.
- Los entregables de cada tarea se declaran en su `output-manifest.json` (evidencia de `review`/`complete`); el enrutamiento por tipo vive en `run.yaml` → `meta.document_type_paths`.
- `justify-omission` se conserva; G6 sigue exigiendo justificar los gates condicionales omitidos.

### Añadido

- `migrate-run`: convierte runs en el formato anterior (JSON).
- Rutas operativas del run declaradas en `operational_artifacts` de `assets/pathmap.json`.
- Pruebas del flujo completo del orchestrator.

## [0.3.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: architecture-asr-and-solution-designer 0.2.0→0.3.0, architecture-conformance-assessor 0.2.0→0.3.0, architecture-context-and-evidence-designer 0.2.0→0.3.0, architecture-decision-governor 0.2.0→0.3.0, architecture-design-orchestrator 0.2.0→0.3.0, architecture-development-handoff 0.2.0→0.3.0, architecture-evolution-governor 0.2.0→0.3.0.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: architecture-evolution-governor 0.1.0→0.2.0, architecture-context-and-evidence-designer 0.1.0→0.2.0, architecture-design-orchestrator 0.1.0→0.2.0, architecture-decision-governor 0.1.0→0.2.0, architecture-conformance-assessor 0.1.0→0.2.0, architecture-asr-and-solution-designer 0.1.0→0.2.0, architecture-development-handoff 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
