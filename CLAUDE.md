# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es este repo

Marketplace de plugins para Claude Code y Codex. Cada plugin vive en `plugins/<nombre>/` con `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json` y `skills/<skill>/SKILL.md` (versión en `metadata.version`). Los catálogos son `.claude-plugin/marketplace.json` y `.agents/plugins/marketplace.json`: un plugin nuevo necesita entrada en ambos. El contenido está en español.

## Comandos

- Validar el catálogo: `claude plugin validate .`
- Pruebas de un plugin: `cd plugins/<plugin> && python -m unittest discover -s tests -v`. Un fichero: `python -m unittest discover -s tests -p test_structure.py`.
- Una sola prueba (desde `plugins/scripts`): `python -m unittest test_run_viewer.TestRunViewer.test_modelo_del_run`.
- Pruebas compartidas: `cd plugins/scripts && python -m unittest test_run_viewer -v` y `python -m unittest test_pathmap_cubre_salidas`. El `discover` completo de `plugins/scripts` (107 pruebas) tarda unos 5 minutos: ejecútalo en segundo plano. Tiene 2 fallos previos a estos cambios: `test_run_core.Core.test_cycle` (la copia del documento no pasa a `stable` tras `approve-gate`) y `test_sync_std.StdSyncTests.test_every_copy_matches_master` (discrepancias de copias).
- Copias de `run_core.py`: `python plugins/scripts/sync_core.py --check` (o `--apply`). Las copias listadas en `plugins/scripts/run_core.targets` deben ser idénticas a `plugins/scripts/run_core.py`; no se editan a mano.
- Estándar OKF: `python plugins/scripts/sync_std.py --check`. Hoy reporta discrepancias ya existentes (lista de tipos de `architecture-design` y el maestro); no las corrijas sin aprobación humana.
- Validar un documento OKF: `python plugins/<plugin>/scripts/validate_okf.py <documento.md>` (requiere PyYAML; en `solution-ideation` el validador está en la raíz del plugin).

## Arquitectura

1. **Orquestadores y skills.** Cada plugin tiene un orquestador que planifica y coordina skills especializados a través de gates (G0…Gn). Un resultado `READY` no equivale a `APPROVED`: solo una decisión `human:` aprueba un gate. Ejemplo de referencia: `plugins/solution-ideation/skills/solution-ideation-orchestrator/SKILL.md`.
2. **Runs (STD-RUN-001).** `plugins/scripts/run_core.py` es el núcleo común del ciclo de un run. Cada orquestador tiene un `scripts/workflow.py` que declara un `SPEC` (tareas, gates, escenarios) y llama a `run_core.main(SPEC)`. El estado va en `.iap_kbm/<plugin>/runs/<run-id>/` (`run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl`, `tasks/`, `gates/`). Los entregables no van al run: van a las rutas de `assets/pathmap.json` del plugin.
3. **Estándar de documentos (STD-OKF-001).** El maestro es `plugins/STD-OKF-001-v*.md`; cada plugin tiene una copia. Un cambio empieza en el maestro, sigue con análisis de impacto y aprobación humana, y solo después se propaga. Las reglas completas están en `plugins/AGENTS.md`, que `plugins/CLAUDE.md` importa: léelas antes de tocar un plugin.
4. **Versionado.** SemVer por plugin y por skill, en el mismo cambio que los modifica, con entrada en `CHANGELOG.md` del plugin. Los plugins en `0.y.z` suben MINOR en los cambios incompatibles.
5. **Visor de runs.** `plugins/scripts/run_viewer/` (`server.py` e `index.html`) lee los runs de todos los plugins: STD-RUN-001 y los formatos anteriores (familias A, B y D) mediante `run_core.LEGACY`. Por defecto solo lee; las acciones de escritura (`start`, `complete`, `approve-gate`) requieren confirmación explícita en el panel y solo se aceptan desde localhost. `approve-gate` usa como actor `human:<usuario del SO>` (inferido en el servidor, no lo envía el cliente).

## Protocolo Epistémico y Anti-Ambigüedad (RF-04, Oleada 2)

**Regla obligatoria para todos los skills productores de documentos OKF:**

### CA-04.1: Aislamiento de Opiniones sin Respaldo
- Toda **definición, regla de negocio o contrato** expresada en una sesión HITL (Human-in-the-Loop) **SIN respaldo en un documento OKF `stable` previo** o evidencia en `tasks/<Tx>/evidence/` debe ser aislada bajo sección `## Supuestos y Brechas Pendientes de Evidencia`.
- Marcar el documento con `x-condition: has-assumptions` en frontmatter.
- **Prohibido:** Redactar opiniones como hechos en el documento final. Ejemplo malo: "El usuario necesita autenticación de dos factores" (si no tiene evidencia); ejemplo correcto: "Supuesto: El usuario necesita autenticación de dos factores (pendiente de validación con PM)".

### CA-04.2: Prohibición de Vacíos y Marcadores
- **Prohibido:** Emitir secciones vacías, `TBD`, `TODO`, `FIXME`, `por definir`, `[completar]`.
- **Acción correcta:** Si falta información para completar una sección obligatoria, **detener la emisión del archivo** y devolver al usuario una **lista puntual de preguntas bloqueantes**.
- Ejemplo: En lugar de emitir "## Criterios de Aceptación\n\nTBD", responder: "Necesito que definas 3 criterios de aceptación para esta historia para poder continuar. ¿Cuáles son?"

### CA-04.3: Herencia de Riesgo en Orquestadores
- Si un **orquestador continúa sin línea base `stable` previa** (excepción autorizada solo en gate de entrada como G2), debe:
  1. Propagar `x-condition: waived-upstream` a **todos** los contratos/documentos que genera.
  2. **Impedir promoción a `stable`** de esos documentos hasta que se cierre la brecha aguas arriba (linea base se vuelve `stable`).
  3. Registrar en `ledger.yaml` la decisión y justificación.

**Verificación automática:** `validate_okf.py --strict-kb` detecta violaciones de CA-04.1 y CA-04.2 antes de aprobación.

## Levantar el run viewer (cuando el usuario lo pida)

- Si el usuario no indica el workspace, pregunta la ruta: la carpeta que contiene `.iap_kbm/`.
- Antes de arrancar, comprueba si ya hay un visor en el puerto 8765 para no iniciar una segunda copia.
- Arranca en segundo plano: `python plugins/scripts/run_viewer/server.py --workspace <ruta> --port 8765`. Indica al usuario la URL `http://127.0.0.1:8765`.
- Las preguntas (`/api/ask`) son de solo lectura. Las acciones (`/api/action`) solo se ejecutan tras la confirmación del usuario en el panel. Para detenerlo, para la tarea en segundo plano.
