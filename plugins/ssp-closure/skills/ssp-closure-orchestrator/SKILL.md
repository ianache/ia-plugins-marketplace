---
name: ssp-closure-orchestrator
description: Coordina el cierre de un SSP: agenda Review, estado del periodo, Retrospective, seguimiento de experimentos y readiness, manteniendo plan, resultados, gates y evidencia bajo .iap_kbm/ssp-closure/runs/<run-id>.
metadata:
  version: "0.4.0"
  author: "COMSATEL"
  type: "orchestrator"
---

# SSP Closure Orchestrator

## Activación y alcance

Usar para coordinar actividades de cierre de un SSP/milestone existente: Sprint Review, Retrospective y/o revisión de readiness previa al release. Acepta como contexto el modo de ciclo de vida del producto, pero no implementa Greenfield/Brownfield/Evolution ni reconstruye una línea base de producto.

## Entradas

`project_id`, `ssp_id`/milestone, periodo, actividades solicitadas, fuentes de historias/TC/defectos, resultados de Review y Retrospective cuando estén disponibles, evidencias de QA y persona responsable de aceptar historias. Registrar las referencias, no copiar secretos.

## Procedimiento

1. Leer `assets/pathmap.json` y `assets/pathmap.md`; validar identificadores y alcance solicitado.
2. Inicializar el run con `python scripts/workflow.py init --workspace <workspace> --run-id <run-id> --project-id <id> --ssp-id <ssp> --period <periodo>`.
3. Crear/usar únicamente `.iap_kbm/ssp-closure/runs/<run-id>/` como raíz operativa. El workflow (STD-RUN-001, todo en YAML) genera `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl`, `tasks/` y `gates/`.
4. Enrutar las tareas de `plan.yaml` y pasar entradas, referencias de fuentes, precondiciones, tipo/ruta OKF y gate correspondiente.
5. Conservar los payloads de agenda, estado y readiness bajo `tasks/<task-id>/evidence/` (rutas en `pathmap.json`, `operational_artifacts.outputs`); la tarea pasa por `start` → `review --evidence` → `complete --evidence` y las propuestas van a `gates/<gate-id>/proposal.yaml`. Un gate solo se aprueba con su tarea `DONE` y una propuesta READY. Los especialistas no editan plan ni gates.yaml.
6. Consolidar datos verificados en un único `STR` por periodo y un único `CLS` por SSP, usando `skills/ssp-closure-orchestrator/templates/status-report.md` y los destinos del pathmap. La consolidación no puede inferir aceptaciones, mediciones o decisiones.
7. Evaluar la propuesta técnica de cada gate; registrar el resultado humano solo cuando haya evidencia y aprobación externa. `approve-gate` captura una declaración de actor, no autentica identidad.
8. Validar documentos con `scripts/check_closure.py` y resolver bloqueos antes de cerrar el run. Conservar la evidencia y resultados; no borrar el directorio.

## Secuencia y dependencias

T1 `review-agenda` precede a T2 `review-status-report`; T3 `retro-agenda` consume los resultados de Review y entrega el CLS tras la ceremonia; T4 `retro-experiment-tracker` consume acciones acordadas; T5 `release-readiness` consume estado y evidencia de QA y aporta sus hallazgos al STR consolidado. Los especialistas emiten `gate_proposal`; el orquestador no aprueba automáticamente.

## Modos de operación

El alcance se selecciona por actividad (`sprint-review`, `sprint-retrospective`, `release-readiness`). Los modos Greenfield/Brownfield/Evolution no aplican al control de ceremonias: el plugin procesa un SSP y evidencia existentes. La ausencia de datos requeridos bloquea la tarea; no se sustituye con inferencias.

## Entregables y rutas

- `STR` en `management/status-reports/`, un informe por periodo.
- `CLS` en `management/closure/`, un cierre por SSP.
- Registros de run y payloads operativos bajo `.iap_kbm/ssp-closure/runs/<run-id>/`. El workflow crea `tasks/T1..T5/evidence/` y `gates/<GATE>/evidence/`; `migrate-run` convierte un run anterior en JSON.

## Restricciones y limitaciones

No aceptar historias, no decidir calidad ni despliegue, no crear issues sin autorización y acceso GitLab, no afirmar que `project_id` fue consultado si no hubo integración, no tratar registro local como autenticación. El script solo comprueba estructura y declaraciones.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este pack coordina el cierre de un SSP consolidando artefactos de orquestadores upstream (requirements, development, testing, etc.). Si alguno de ellos procede sin línea base `stable` previa (decisión registrada como `x-condition: waived-upstream` en su ledger), registrar en `ledger.yaml` que el cierre del SSP refleja esos riesgos heredados. Bloquear la promoción a `stable` del `CLS` si contiene referencias a documentos bajo waived-upstream sin aprobación explícita del usuario.

## Promoción a `stable` y reapertura

- Al ejecutar `approve-gate` con un actor `human:<id>`, el script pone `status: stable` en el frontmatter de los artefactos que cubre el gate, deja `x-condition` en `null` (si la clave existía) y registra los archivos y su hash en el registro del gate (`artifacts`). Solo cambia esas líneas del frontmatter; no toca el cuerpo ni escribe `verified`.
- Las skills especialistas dejan sus artefactos en `draft`: nunca asignan `stable`.
- `reopen-gate` (solo `human:`, con motivo) anula la aprobación: los artefactos del gate vuelven a `draft` y los gates posteriores ya aprobados quedan `at_risk` como señal. `accept-risk` (solo `human:`) registra que se acepta ese riesgo sin reabrirlos.
- Este plugin no tiene `reopen-task`: reabrir un gate es la forma de rehacer su trabajo.
- Un artefacto aprobado que se edita después de la aprobación vuelve a `draft` y reabre su gate; el script lo detecta por hash en el siguiente comando.
- `approve-gate` no autentica identidad: registra la declaración `human:` recibida. Ver `STD-OKF-001-v0.4.0-stable.md` y `scripts/workflow.py <comando> --help`.
- Gates aprobados antes de esta regla no tienen `artifacts` en su registro y sus documentos siguen en `draft`: para promoverlos, un humano ejecuta `reopen-gate` y luego `approve-gate` con su propio actor `human:<id>` (los gates posteriores quedan `at_risk` y se resuelven con `accept-risk`). Ningún agente promueve sin esa decisión.
