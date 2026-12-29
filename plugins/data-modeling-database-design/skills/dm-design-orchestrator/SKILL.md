---
name: dm-design-orchestrator
description: Coordinar diseño de datos Greenfield, Brownfield y Evolution mediante plan DAG, tareas, evidencias y gates.
metadata:
  version: "0.4.0"
---
# dm-design-orchestrator

## Contrato de orquestación
1. Determinar escenario (`greenfield`, `brownfield`, `evolution`) y alcance autorizado.
2. Ejecutar `scripts/workflow.py init` para generar `.iap_kbm/data-modeling-database-design/runs/<run-id>/` y `design/database/<run-id>/`.
3. Completar fuentes y ADR en `scope.yaml`; solicitar aprobación humana de G0.
4. Asignar cada tarea a uno de los seis skills; respetar dependencias, validar outputs y registrar evidencias.
5. Gates con significado fijo: G1 reconstrucción As-Is; G2 ownership de datos; G3 modelo lógico; G4 modelo físico; G5 migración y compatibilidad; G6 validación y handoff. Cada escenario usa solo los que aplican y cada tarea entra por el gate de cierre de la anterior (G0 la primera):
   - `greenfield`: G2, G3, G4, G5 (migración inicial) y G6. No hay As-Is.
   - `brownfield`: G1, G2 y G6. Reconstruye y valida; no diseña To-Be ni migraciones.
   - `evolution`: G1 a G6.
6. Mantener separación de archivos operativos en `.iap_kbm/data-modeling-database-design/runs/<run-id>` y documentos conceptuales en `design/database/<run-id>`.
7. Publicar en KB mediante MR aprobado; entregar scripts de migración al repositorio de código según ADR; nunca hacer commit automático.

## Comandos
- `python scripts/workflow.py init --workspace . --run-id DEMO --scenario evolution`
- `python scripts/workflow.py check --workspace . --run-id DEMO`
- `python scripts/workflow.py status --workspace . --run-id DEMO`
- `python scripts/workflow.py approve-gate --workspace . --run-id DEMO --gate G0 --actor human:reviewer --evidence MR-123`
- `python scripts/workflow.py start --workspace . --run-id DEMO --task T01 --actor agent:dm`
- `python scripts/workflow.py review --workspace . --run-id DEMO --task T01 --evidence path/to/evidence`
- `python scripts/workflow.py complete --workspace . --run-id DEMO --task T01 --evidence path/to/evidence`
- `python scripts/workflow.py migrate-run --workspace . --run-id DEMO` (convierte un run anterior)

## Estados de tarea
`PENDING` → `IN_PROGRESS` → `IN_REVIEW` → `DONE` (STD-RUN-001); `BLOCKED` y `FAILED` se retoman con `start`; `update` registra `BLOCKED`, `FAILED` o `SKIPPED` con motivo. Iniciar exige el gate de entrada aprobado y dependencias `DONE`; `review` y `complete` exigen entregables y evidencia existentes (copiada a `tasks/<Tx>/evidence/` con sha256). Cada transición queda en `ledger.yaml` y `events.jsonl`.

## Gates
La aprobación es una declaración registrada, no una verificación de identidad; integrar controles de GitLab antes de producción. Nunca autoaprobar. G6 requiere trazabilidad a FDT y fuentes, revisión de migraciones y rutas de handoff.

## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere línea base upstream (p.ej., información de `business-knowledge`, arquitectura de `architecture-design`, o especificaciones de `solution-ideation`) sin `status: stable`, propagar `x-condition: waived-upstream` a todos los documentos OKF generados (esquemas, migraciones, modelos de datos) y bloquear su promoción a `stable` hasta que se cierren las brechas aguas arriba. Registrar en `ledger.yaml` la decisión y justificación.

## Promoción a `stable` y reapertura

- Al ejecutar `approve-gate` con un actor `human:<id>`, el script pone `status: stable` en el frontmatter de los artefactos que cubre el gate, deja `x-condition` en `null` (si la clave existía) y registra los archivos y su hash en el registro del gate (`artifacts`). Solo cambia esas líneas del frontmatter; no toca el cuerpo ni escribe `verified`.
- Las skills especialistas dejan sus artefactos en `draft`: nunca asignan `stable`.
- `reopen-gate` (solo `human:`, con motivo) anula la aprobación: los artefactos del gate vuelven a `draft` y los gates posteriores ya aprobados quedan `at_risk` como señal. `accept-risk` (solo `human:`) registra que se acepta ese riesgo sin reabrirlos.
- `reopen-task` reabre una tarea terminada; si su gate estaba aprobado, también se reabre.
- Un artefacto aprobado que se edita después de la aprobación vuelve a `draft` y reabre su gate; el script lo detecta por hash en el siguiente comando.
- `approve-gate` no autentica identidad: registra la declaración `human:` recibida. Ver `STD-OKF-001-v0.4.0-stable.md` y `scripts/workflow.py <comando> --help`.
- Gates aprobados antes de esta regla no tienen `artifacts` en su registro y sus documentos siguen en `draft`: para promoverlos, un humano ejecuta `reopen-gate` y luego `approve-gate` con su propio actor `human:<id>` (los gates posteriores quedan `at_risk` y se resuelven con `accept-risk`). Ningún agente promueve sin esa decisión.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
