# Diseño — Estandarización de los orquestadores (YAML, plan, ledger, evidencias y pathmap)

Estado: **E1, E2 y E7 aprobadas** (2026-11-28); E3–E6 con el valor recomendado. Implementación al 2026-12-12: ver §4. Fecha original: 2026-11-28. Última actualización del AS-IS: 2026-12-12 (verificado por lectura de código; no se ejecutaron runs).

## 1. Alcance y método

- **Revisión inicial (2026-11-28):** 16 `workflow.py` (12 plugins) y los orquestadores que solo existían como `SKILL.md`.
- **AS-IS verificado (2026-12-12):** 13 `workflow.py` a nivel de plugin (architecture-design, business-knowledge, data-modeling-database-design, ddd-domain-design, microservice-api-design, mobile-application-design, postman-test-automation, project-management, requirements-engineering, ssp-closure, ux-design, ux-ui-design, web-platform-design) y 2 a nivel de skill (af-requirements-orchestrator y solution-ideation-orchestrator). Los orquestadores de business-knowledge y project-management a nivel de skill no se han verificado.
- **Sin `workflow.py` a nivel de plugin:** bi-analytics, infra-architecture-design, qa-design, uow-development-design, web-development, mobile-development, kb-quality-consistency-assurance (este último solo tiene scripts de CI/CD y validación). Su orquestación está en los SKILL.md y no se ha verificado a nivel de skill.
- La auditoría de pathmaps es una heurística (tipos de las plantillas frente a las claves del pathmap): señala dónde mirar, no es un veredicto.

## 2. Estado actual (AS-IS)

### 2.1 Formato y archivos del run (AS-IS, verificado el 2026-12-12)

Verificación por lectura de `scripts/workflow.py` (o `skills/*/scripts/workflow.py`), de `plugins/scripts/run_core.py` (fuente común) y de `plugins/scripts/run_core.targets`. No se ejecutaron runs ni se compararon contenidos de las copias del núcleo. La columna «Familia previa» conserva la clasificación de la versión anterior de esta sección (2026-11-28).

| Grupo actual | Plugins | Familia previa | Archivos del run | Formato |
|---|---|---|---|---|
| **N1. Núcleo común STD-RUN-001** | requirements-engineering, business-knowledge, project-management, ddd-domain-design, microservice-api-design, ssp-closure, ux-design, architecture-design, data-modeling-database-design, solution-ideation (orquestador de skill) | A, B, C (parte), D, F | `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `scope.yaml` (opcional), `events.jsonl`, `tasks/<Tx>/` (`result.yaml`, `evidence/`, `usage.yaml`), `gates/<Gx>/` (`proposal.yaml`, `decision.yaml`, `evidence/`) | YAML; `events.jsonl` como log |
| **N2. Motor propio** | mobile-application-design, ux-ui-design, web-platform-design | C | mobile: `state.json`, `execution-plan.json`, `gate-register.json`, `scope-manifest.yaml`. ux-ui: `state.json`, `gate-register.json`, `plan.yaml`, `scope-manifest.yaml`. web-platform: `state.json` (con los gates), `execution-plan.yaml`, `scope-manifest.yaml` | JSON. Los `.yaml` de estos plugins contienen JSON, salvo `plan.yaml` de ux-ui (texto plano) |
| **N3. Sin workflow a nivel de plugin** | bi-analytics, infra-architecture-design, qa-design, uow-development-design, web-development, mobile-development, kb-quality-consistency-assurance | E, F | Ninguno a nivel de plugin; la orquestación está descrita en los SKILL.md. Sin verificar a nivel de skill | No aplica |
| **Fuera de sincronización** | postman-test-automation | No clasificada (posterior a la auditoría) | `scripts/workflow.py` y `scripts/run_core.py` | No verificado. Su `run_core.py` no figura en `run_core.targets` y mide 56 525 bytes frente a 57 492 de la copia canónica |

Notas:

- **Evidencia.** En N1, la evidencia se copia al run y se registra con `sha256` (changelog de requirements-engineering 0.5.0). En N2, el comando comprueba que el archivo exista dentro de la carpeta de entregables, sin hash.
- **Copias del núcleo.** `run_core.targets` declara 13 carpetas de 10 plugins (incluido el orquestador de skill de solution-ideation). Las copias de nivel de plugin y la de solution-ideation miden 57 492 bytes, igual que la canónica. Es una comprobación por tamaño, no por contenido. Las copias de skill de business-knowledge y project-management no se han verificado.
- **Versión del estándar.** El changelog de requirements-engineering cita STD-RUN-001 v0.1.0. En `plugins/` también existe `STD-RUN-001-v0.2.0.md`, cuya implementación en el núcleo no se ha verificado.
- **No revisado:** courses.

### 2.2 Divergencias actuales

- **Formato.** N1 escribe YAML (`run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`) y usa `events.jsonl` como log. N2 escribe JSON, incluso en archivos `.yaml`. El manifiesto de salida de architecture-design es JSON (`producer`, `inputs`, `outputs`…) y viaja como evidencia.
- **Registros.** N1 separa plan, ledger y gates. N2 los funde en `state.json` (y en `gate-register.json` en mobile y ux-ui).
- **Vocabulario de estados.** N1 usa mayúsculas: tareas `PENDING`, `IN_PROGRESS`, `IN_REVIEW`, `DONE`, `BLOCKED`, `FAILED`, `SKIPPED`; gates `PENDING`, `PROPOSED`, `APPROVED`, `OMITTED`, `REOPENED`. N2 usa minúsculas (`pending`, `in_progress`, `done`, `approved`). infra no se ha verificado.
- **Evidencias.** N1 copia la evidencia de tarea a `tasks/<Tx>/evidence/` con `sha256`. En gates, la copia se hace si el archivo está dentro del workspace; si no, se guarda referencia (según `gate_evidence` del plugin). N2 comprueba la existencia del archivo dentro de la carpeta de entregables, sin hash.
- **Aprobación de gates.** En N1, `proposal` es opcional por defecto y `required` lo exige. N2 aprueba directamente, sin propuesta.
- **Ubicación de salidas.** N1 declara `outputs` por tarea con `type` y `path` tomados del pathmap (`document_types` o `skill_outputs`). N2 usa `output_files` (mobile y ux-ui) o `deliverable_root` (web-platform). architecture-design resuelve salidas con `skill_outputs`.
- **Dependencias.** N1 importa PyYAML siempre. N2 lo usa solo para aprobar G0.
- **Alcance.** N1 escribe `scope.yaml`; N2 escribe `scope-manifest.yaml`.

### 2.3 Pathmap (AS-IS)

El pathmap se expresa de varias formas: `document_types`, `artifacts`, `output_files`, `deliverable_root`, `skill_outputs`, `task_outputs`, `artifact_routing` o nada. Ninguno de los verificados usa la clave `files` que propone §3.6.

| Situación | Plugins | Fuente |
|---|---|---|
| `document_types` con `artifacts` | requirements-engineering, postman-test-automation | verificado |
| `document_types` con `skill_outputs` | architecture-design | verificado (código) |
| `output_files` | mobile-application-design, ux-ui-design | verificado (código) |
| `deliverable_root` | web-platform-design | verificado (código) |
| `document_types` | business-knowledge, project-management, ddd-domain-design, microservice-api-design, qa-design, uow-development-design, ssp-closure, ux-design, data-modeling-database-design | auditoría de 2026-11-28; no re-verificado |

Brechas verificadas en esta revisión:

- **requirements-engineering.** La tarea T03 declara la salida `acceptance-review`, que no tiene entrada en el pathmap. `build_plan` usa `requirements/acceptance-review` como fallback. Incumple §3.6 y la regla del SKILL de bloquear tipos desconocidos.
- **postman-test-automation.** El mismo mapping aparece con tres nombres y tres ubicaciones: `tasks/T04/tc-mapping.md` (en `task_outputs`), `tc-request-mapping.yaml` (en el contrato) y `testing/<microservice>/mapping/TC-MAPPING-{run}.md` (en el SKILL y en el generador). Además, `task_outputs` sitúa salidas dentro del run, contra §3.2.

Pendientes de re-verificar (auditoría de 2026-11-28):

- architecture-design: `ACP`, `ADH`, `CFR` y `GOV` no tienen ruta en el pathmap.
- kb-quality-consistency-assurance: sin tipos ni archivos (`QAR`).
- `pathmap.json` ausente en bi-analytics, web-development, mobile-development y courses.
- infra-architecture-design: mapa nombre ↔ código pendiente.

## 3. Propuesta

### 3.1 Principios

1. **YAML en todo registro operativo** (plan, ledger, gates, scope, run, resultados). El único archivo no YAML es el log de eventos append-only (`events.jsonl`), porque YAML no es apto para anexar de forma atómica. Esto es lo que ya implementa el núcleo (decisión E3).
2. **Un solo contrato de run para todos los plugins.** Cada plugin solo declara su grafo (tareas, gates, dependencias, salidas).
3. **Un núcleo común** con las transiciones, la validación de evidencias y la promoción a `stable`. Se copia en las carpetas listadas en `plugins/scripts/run_core.targets` con `sync_core.py`, siguiendo el patrón de `sync_std.py` y `sync_promote.py`. Cada plugin se distribuye por separado, por eso se copia en lugar de importarse.
4. **Toda salida declarada en el pathmap** (§3.6).

### 3.2 Estructura del run

```
<orchestrator_root>/<run-id>/
  run.yaml            # manifiesto: run_id, plugin, plugin_version, pathmap_version, workspace_root, created_at, status (IN_PROGRESS/DONE), meta (escenario y datos del plugin)
  plan.yaml           # grafo: tareas, dependencias, salidas y gates; `revision` se incrementa si cambia
  ledger.yaml         # estado de cada tarea, evidencias e historial de transiciones
  gates.yaml          # estado de cada gate: propuesta, decisión, artifacts, at_risk, reopened
  scope.yaml          # manifiesto de alcance (solo si el plugin lo declara)
  events.jsonl        # log append-only de eventos
  migration.yaml      # solo en runs migrados; los originales quedan en legacy/
  tasks/
    T01/
      result.yaml     # resultado que la skill declara al terminar (submit-result)
      evidence/       # evidencias copiadas, con sha256 en el ledger
      usage.yaml      # tokens y duración medidos al cerrar la tarea
  gates/
    G1/
      proposal.yaml   # propuesta del gate (si la hay)
      decision.yaml   # decisión humana: actor, evidencia, fecha y actor_authenticated_by_script
      evidence/       # evidencia de la decisión, si el archivo está en el workspace
```

Los entregables (documentos OKF) no viven en la carpeta del run: van a las rutas que define el pathmap.

### 3.3 Esquemas mínimos

`plan.yaml`
```yaml
schema_version: "1.0.0"
run_id: r1
plugin: ddd-domain-design
tasks:
  - {id: T01, skill: ddd-domain-discovery, gate: G1, depends_on: [], outputs: [{type: DDD, path: design/domain/}]}
gates:
  - {id: G1, title: Descubrimiento, after: [T01], requires: [], proposal: optional}
```

`ledger.yaml`
```yaml
tasks:
  T01: {status: DONE, execution_id: x, evidence: [{path: tasks/T01/evidence/a.md, sha256: …}], at_risk: null}
history:
  - {task: T01, from: IN_PROGRESS, to: DONE, at: "2026-11-28T10:00:00-05:00", actor: process:run-core}
```

`gates.yaml`
```yaml
G1: {status: APPROVED, proposal: {result: READY, checks: […], evidence_refs: […]}, decision: {actor: "human:ana", evidence: MR-42, at: "…", actor_authenticated_by_script: false}, artifacts: [{path: …, sha256: …}], at_risk: null}
```

### 3.4 Vocabulario de estados

- **Tarea:** `PENDING` → `IN_PROGRESS` → `IN_REVIEW` → `DONE`; laterales `BLOCKED`, `FAILED`, `SKIPPED`. `READY` no es un estado de tarea. Lo que sí se registra es el resultado de la propuesta de gate.
- **Resultado de propuesta:** `READY`, `CONDITIONAL`, `NOT_READY`, `UNCERTAIN` o `BLOCKED`, guardado en `gates/<Gx>/proposal.yaml`. Un resultado `READY` no equivale a `APPROVED`.
- **Gate:** `PENDING` → `PROPOSED` → `APPROVED`; laterales `OMITTED` y `REOPENED`. La propuesta es obligatoria o no según el plan (`proposal: required|optional`; por defecto, `optional`). Los gates opcionales se aprueban sin propuesta previa.
- Mayúsculas siempre; no hay booleanos `approved`.
- **Pendiente de migrar:** N2 usa minúsculas y valores booleanos de aprobación (ver §2.2). infra no se ha verificado.

### 3.5 Evidencias por tarea

- La evidencia de la tarea `Tx` va en `tasks/Tx/evidence/`; la de la decisión del gate en `gates/Gx/evidence/`.
- Al registrar evidencia de tarea (`review` o `complete`), el núcleo copia el archivo, calcula su `sha256` y lo registra en el ledger. Rechaza archivos inexistentes y rutas fuera del workspace. En `submit-result`, el hash de los artefactos debe coincidir.
- En gates, la evidencia se copia si el archivo está dentro del workspace. Si no, se acepta una referencia cuando el plugin lo permite (`gate_evidence`).
- La verificación de evidencias está en el núcleo: `problems()` revisa que cada tarea `DONE` tenga evidencia y que su `sha256` coincida. Los plugins no la reimplementan.

### 3.6 Regla de pathmap

Esquema único, obligatorio en cada plugin con skills especializadas:

```json
{
  "document_types": {"ADR": "architecture/adrs/"},
  "files": {"as-is/mobile-as-is-assessment.md": {"type": "MOB", "skill": "mobile-application-reconstruction-analyzer"}},
  "orchestrator_root": ".iap_kbm/<plugin>/runs/"
}
```

- Cada skill declara en su `SKILL.md` los tipos o archivos que produce; el pathmap debe resolver **todos**. `files` sirve para salidas con nombre fijo; `document_types` para series (`ADR-001`, …).
- La prueba común `test_pathmap_cubre_salidas` (en `plugins/scripts/`) debe fallar si una plantilla o salida declarada no tiene ubicación, y si el pathmap define un tipo que ninguna skill produce. No la llama ninguno de los plugins verificados.
- Brechas: ver §2.3.

### 3.7 Comandos

Comandos del núcleo, según `run_core.main` (cada plugin puede añadir los suyos):

- `init`: crea el run a partir del `build_plan` del plugin (`--scenario` y `--justification` si omite gates).
- `status`, `check` (con `--ci` para detectar derivación SHA-256 de artefactos `stable`).
- `start`, `review`, `complete` (con `--evidence`). `review` lleva la tarea a `IN_REVIEW`. Si el plugin exige revisión, `complete` solo cierra desde `IN_REVIEW`.
- `update` (a `BLOCKED`, `FAILED` o `SKIPPED`, con `--reason`).
- `submit-result` (el especialista entrega su resultado con `task_id`, `execution_id` y `status`).
- `attach-session` (vincula la sesión de Claude Code a una tarea en curso).
- `propose-gate` (con `--result` y `--check`), `approve-gate` (con `--actor human:<id>` y `--evidence`).
- `reopen-gate`, `reopen-task`, `accept-risk` (con `--actor human:<id>` y `--reason`).
- `usage` (tokens y duración por tarea, desde el transcript de la sesión).
- `migrate-run` (convierte un run anterior a STD-RUN-001).

La promoción a `stable` y la reapertura ya están en el núcleo.

### 3.8 Compatibilidad y migración

- `migrate-run` convierte un run anterior a la estructura de §3.2. Los archivos originales se mueven a `legacy/` (no se editan) y se escribe `migration.yaml` con el mapeo.
- El núcleo declara tres lectores de formatos anteriores: `family-a`, `family-b` y `family-d`. Las familias C, E y F no tienen lector.
- Los runs ya aprobados conservan sus aprobaciones (actor, evidencia, fecha); no se rehacen.

## 4. Decisiones que requieren aprobación

Estado de implementación al 2026-12-12 en cada decisión.

- **E1 — Contrato único de run (§3.2).** ¿Se adopta la estructura propuesta para todos los plugins, incluida la separación plan / ledger / gates?
  - *Estado:* implementada en N1 (10 plugins y solution-ideation). Pendiente en N2 (3 plugins).
- **E2 — PyYAML como dependencia.** Hoy ddd y microservice ya lo requieren; pasarían a requerirlo los demás. Con la red apagada no se puede instalar: ¿se acepta la dependencia o se incluye un escritor/lector YAML mínimo en el núcleo?
  - *Estado:* aceptada e implementada. El núcleo importa `yaml` y N2 lo usa solo para aprobar G0.
- **E3 — Log de eventos.** `events.jsonl` (recomendado, anexado atómico) o `events.yaml` multi-documento.
  - *Estado:* implementada: `events.jsonl`.
- **E4 — Vocabulario de estados (§3.4)**, incluido unificar `COMPLETED` → `DONE` y la propuesta opcional/obligatoria por gate.
  - *Estado:* parcial. El núcleo ya tiene el vocabulario unificado y la propuesta opcional/obligatoria. N2 sigue en minúsculas. infra no se ha verificado.
- **E5 — Carpeta por tarea (`tasks/Tx/`) y por gate (`gates/Gx/`)** para evidencias, y copia vs. referencia del archivo de evidencia.
  - *Estado:* implementada en N1. En gates, se copia si el archivo está en el workspace; si no, se usa referencia.
- **E6 — Pathmap único (§3.6)** y la prueba que lo exige; incluye crear `pathmap.json` donde falta.
  - *Estado:* pendiente. Ninguno de los plugins verificados usa `files`. Hay brechas (§2.3) y la prueba común no está integrada en los plugins.
- **E7 — Orden de adopción.** Propuesta: (1) maestro y núcleo + pruebas; (2) familia A (6 scripts casi idénticos); (3) B y D; (4) C y E; (5) F (bi, qa, uow, kb, solution-ideation, web-development, mobile-development) adoptan el núcleo con un `workflow.py` mínimo.
  - *Estado:* parcial. Adoptado: requirements-engineering, business-knowledge y project-management (A); ddd-domain-design y microservice-api-design (B); ssp-closure y ux-design (D); architecture-design y data-modeling-database-design (C, parte); solution-ideation (F, a nivel de skill). Pendiente: mobile-application-design, ux-ui-design y web-platform-design (C, N2); infra (E, no verificado); bi-analytics, qa-design, uow-development-design, kb-quality-consistency-assurance, web-development y mobile-development (F, sin `workflow.py` a nivel de plugin).

## 5. Impacto (clasificación según AGENTS.md)

`ROMPE_COMPATIBILIDAD`: cambia el formato, los nombres y la ubicación de los archivos del run, y los estados. La regla de versionado de `CLAUDE.md` raíz dice que los plugins en `0.y.z` suben MINOR en los cambios incompatibles; por eso requirements-engineering lo aplicó como 0.5.0. Desde `1.0.0`, el cambio sería MAJOR. El estándar ya existe como `STD-RUN-001` en `plugins/` (v0.1.0 y v0.2.0), separado de `STD-OKF-001`, que trata de documentos y no de runs.

Afecta a los `workflow.py` de los plugins pendientes de migrar (N2 y el resto de N3), a los `SKILL.md` de los orquestadores y a sus pruebas. No toca los documentos OKF ya generados.

## 6. Riesgos

- **El cambio es amplio.** Se mitiga con adopción por fases y `migrate-run`. Ya se ha aplicado en N1.
- **Materializado: copia del núcleo fuera de sincronización.** La copia de postman-test-automation no figura en `run_core.targets` y tiene otro tamaño. Se mitiga con `sync_core.py --check` en las pruebas, igual que `sync_promote.py`. Todavía no se ha verificado si esa comprobación está activa.
- **Unificar estados toca contratos de skills** (p. ej. los registros YAML de kb con `condition`, y los estados en minúsculas de N2). Hay que revisarlos en la fase correspondiente.
- **Divergencia entre el pathmap y el run.** En postman-test-automation, `task_outputs` sitúa salidas en el run, lo que contradice §3.2. Se corrige al unificar el pathmap (E6).
