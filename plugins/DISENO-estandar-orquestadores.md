# Diseño — Estandarización de los orquestadores (YAML, plan, ledger, evidencias y pathmap)

Estado: **E1, E2 y E7 aprobadas** (2026-11-28); E3–E6 con el valor recomendado. Fases 0 y 1 implementadas (`STD-RUN-001-v0.1.0.md`, `scripts/run_core.py`). Fecha: 2026-11-28.

## 1. Alcance y método

Se revisaron los 16 `workflow.py` (12 plugins) y los orquestadores que solo existen como `SKILL.md`: bi-analytics, qa-design, solution-ideation, uow-development-design, kb-quality-consistency-assurance, web-development y mobile-development. La auditoría de pathmaps es una heurística (tipos de las plantillas frente a las claves del pathmap): señala dónde mirar, no es un veredicto.

## 2. Estado actual

### 2.1 Formato y archivos del run

| Familia | Plugins | Archivos del run | Formato |
|---|---|---|---|
| A | requirements-engineering, business-knowledge, project-management (×2 scripts cada uno) | `execution-plan`, `task-ledger`, `gate-register` | JSON |
| B | ddd-domain-design, microservice-api-design | `execution-plan`, `task-ledger`, `gate-register`, `scope-manifest`, `run-status.md` | YAML |
| C | architecture-design, mobile-application-design, ux-ui-design, data-modeling-database-design, web-platform-design | `state.json` único (+ `execution-plan`/`plan`, `gate-register`, `scope-manifest`) | JSON, YAML mixto |
| D | ssp-closure, ux-design | `run-manifest`, `execution-plan`, `plan-status`, `gate-register`, `task-results/Tx/`, `evidence/Gx/` | JSON |
| E | infra-architecture-design | `plan.json` + `plan.json.events.jsonl` | JSON |
| F | bi-analytics, qa-design, uow, kb (documentados, sin script) | `plan.yaml` / `run-plan.yaml` | YAML (sin script) |

### 2.2 Divergencias que cuestan

- **Formato:** 11 de 16 scripts escriben JSON; solo ddd y microservice escriben YAML.
- **Ledger:** unos separan plan, ledger y gates (A, B); otros los funden en `state.json` (C); infra los funde en `plan.json`.
- **Vocabulario de estados:** tareas `DONE`/`done`/`COMPLETED`; gates `APPROVED`/`approved`/booleano `approved`/`PENDING_PROPOSAL`+`PENDING_APPROVAL`/`OMITTED`. Cada script reimplementa las transiciones.
- **Evidencias:** solo D crea carpetas `task-results/Tx/` y `evidence/Gx/`. En el resto la evidencia es una referencia libre (ruta o texto) sin carpeta por tarea, y `check_evidence` se reimplementa en cada script.
- **Gate:** A, C y E aprueban directamente; B y D exigen antes `propose-gate`.
- **Ubicación de salidas:** `output_paths` por tipo (A), rutas exactas (B, C), absolutas (microservice), listas `output_files` (mobile, ux-ui), manifiestos de salida (architecture).

### 2.3 Pathmap: regla «todo documento de una skill especializada tiene su ubicación definida»

Hoy el pathmap se expresa de cuatro formas: `document_types` (tipo → carpeta), `artifacts`, `output_files` (lista de archivos) o nada.

| Situación | Plugins |
|---|---|
| Tipos definidos por `document_types` | business-knowledge, requirements-engineering, project-management, ddd, microservice, qa-design, uow, ssp-closure, ux-design, data-modeling |
| Por `output_files` (archivo exacto) | mobile-application-design, ux-ui-design, web-platform-design, solution-ideation |
| **Brecha confirmada: tipo producido sin ruta** | architecture-design: las plantillas producen `ACP`, `ADH`, `CFR`, `GOV` y el pathmap solo define ADR, ASR, C4, SEQ, API, DSP |
| **Brecha: sin tipos ni archivos** | kb-quality-consistency-assurance (solo `orchestrator_root`; produce informes `QAR`) |
| **Brecha: sin `pathmap.json`** | bi-analytics (solo `pathmap.md`), web-development, mobile-development, courses |
| A verificar | infra-architecture-design define rutas por nombre (`topology`, …) y sus plantillas usan códigos (`ITP`, …); debe haber un mapa nombre ↔ código |

## 3. Propuesta

### 3.1 Principios

1. **YAML en todo registro operativo** (plan, ledger, gates, scope, run, resultados). El único archivo no YAML es el log de eventos append-only (`events.jsonl`), porque YAML no es apto para anexar de forma atómica; si prefieres YAML puro, usar `events.yaml` multi-documento (decisión E3).
2. **Un solo contrato de run para todos los plugins**; cada plugin solo declara su grafo (tareas, gates, dependencias, salidas).
3. **Un núcleo común** con las transiciones, la validación de evidencias y la promoción a `stable` ya implementada, copiado con un script de sincronización (mismo patrón que `sync_std.py` y `sync_promote.py`). Cada plugin se distribuye por separado, por eso se copia en lugar de importarse.
4. **Toda salida declarada en el pathmap** (§3.6).

### 3.2 Estructura única del run

```
<orchestrator_root>/<run-id>/
  run.yaml            # manifiesto: run_id, plugin, versión de pathmap y de esquema, modo/escenario, workspace_root, deliverable_root, estado, creado
  plan.yaml           # grafo inmutable: tareas, dependencias, salidas, gates (se versiona con revision si cambia)
  ledger.yaml         # estado de cada tarea e historial de transiciones
  gates.yaml          # registro de gates: propuesta, decisión, artifacts, at_risk, reopened
  scope.yaml          # manifiesto de alcance (cuando el plugin lo usa)
  events.jsonl        # log append-only de eventos
  tasks/
    T01/
      result.yaml     # lo que la skill declara al terminar (estado, salidas, hash)
      evidence/       # archivos de evidencia de la tarea
    T02/ ...
  gates/
    G1/
      proposal.yaml   # propuesta (si el gate la exige)
      decision.yaml   # aprobación humana: actor, evidencia, fecha
      evidence/       # referencias de la decisión
```

Los entregables (documentos OKF) no viven en la carpeta del run: siguen en el `deliverable_root` o carpetas de `document_types` del pathmap.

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
  - {task: T01, from: IN_PROGRESS, to: DONE, at: "2026-11-28T10:00:00-05:00", actor: process:workflow}
```

`gates.yaml`
```yaml
G1: {status: APPROVED, proposal: {result: READY, evidence_refs: […]}, decision: {actor: "human:ana", evidence: MR-42, at: "…"}, artifacts: [{path: …, sha256: …}], at_risk: null}
```

### 3.4 Vocabulario único de estados

- **Tarea:** `PENDING` → `IN_PROGRESS` → `IN_REVIEW` → `DONE`; laterales `BLOCKED`, `FAILED`, `SKIPPED`. `READY` no se almacena: se deriva de dependencias `DONE` y gates requeridos aprobados. (Hoy infra usa `COMPLETED`; se unifica a `DONE`.)
- **Gate:** `PENDING` → `PROPOSED` → `APPROVED`; laterales `OMITTED` y `REOPENED`. La propuesta es obligatoria o no según el plan (`proposal: required|optional`), de modo que A, C y E sigan aprobando directo.
- Mayúsculas siempre; se eliminan los booleanos `approved`.

### 3.5 Evidencias por tarea

- La evidencia de la tarea `Tx` va en `tasks/Tx/evidence/`; la de la decisión del gate en `gates/Gx/evidence/`.
- El comando de cierre copia o referencia el archivo, calcula `sha256` y lo registra en el ledger; rechaza rutas fuera del workspace y hashes que no coinciden (hoy cada script lo hace a su manera).
- Un solo `check_evidence` en el núcleo.

### 3.6 Regla de pathmap (tu requisito)

Esquema único, obligatorio en cada plugin con skills especializadas:

```json
{
  "document_types": {"ADR": "architecture/adrs/"},
  "files": {"as-is/mobile-as-is-assessment.md": {"type": "MOB", "skill": "mobile-application-reconstruction-analyzer"}},
  "orchestrator_root": ".iap_kbm/<plugin>/runs/"
}
```

- Cada skill declara en su `SKILL.md` los tipos o archivos que produce; el pathmap debe resolver **todos**. `files` sirve para salidas con nombre fijo; `document_types` para series (`ADR-001`, …).
- Una prueba común (`test_pathmap_cubre_salidas`) falla si una plantilla o salida declarada no tiene ubicación, y si el pathmap define un tipo que ninguna skill produce.
- Brechas a cerrar: architecture-design (`ACP`, `ADH`, `CFR`, `GOV`), kb-quality-consistency-assurance (`QAR` y sus informes), `pathmap.json` en bi-analytics, web-development, mobile-development y courses, y el mapa nombre ↔ código de infra.

### 3.7 Comandos comunes

`init`, `status`, `check`, `start`, `complete` (con evidencia), `submit-result`, `propose-gate`, `approve-gate`, `reopen-gate`, `reopen-task`, `accept-risk`, `migrate-run`. Cada plugin añade solo lo propio (p. ej. `justify-omission` en architecture). La promoción a `stable` y la reapertura (PR #4) pasan al núcleo sin cambiar su comportamiento.

### 3.8 Compatibilidad y migración

- `migrate-run` convierte un run existente (JSON o `state.json`) a la estructura §3.2, conserva el original como `legacy/` y deja un `migration.yaml` con el mapeo.
- El núcleo lee la estructura anterior en modo solo lectura durante una versión; no escribe en ella.
- Los runs ya aprobados conservan sus aprobaciones (actor, evidencia, fecha); no se rehacen.

## 4. Decisiones que requieren aprobación

- **E1 — Contrato único de run (§3.2).** ¿Se adopta la estructura propuesta para todos los plugins, incluida la separación plan / ledger / gates?
- **E2 — PyYAML como dependencia.** Hoy ddd y microservice ya lo requieren; pasarían a requerirlo los demás. Con la red apagada no se puede instalar: ¿se acepta la dependencia o se incluye un escritor/lector YAML mínimo en el núcleo?
- **E3 — Log de eventos.** `events.jsonl` (recomendado, anexado atómico) o `events.yaml` multi-documento.
- **E4 — Vocabulario de estados (§3.4)**, incluido unificar `COMPLETED` → `DONE` y la propuesta opcional/obligatoria por gate.
- **E5 — Carpeta por tarea (`tasks/Tx/`) y por gate (`gates/Gx/`)** para evidencias, y copia vs. referencia del archivo de evidencia.
- **E6 — Pathmap único (§3.6)** y la prueba que lo exige; incluye crear `pathmap.json` donde falta.
- **E7 — Orden de adopción.** Propuesta: (1) maestro y núcleo + pruebas; (2) familia A (6 scripts casi idénticos); (3) B y D; (4) C y E; (5) F (bi, qa, uow, kb, solution-ideation, web-development, mobile-development) adoptan el núcleo con un `workflow.py` mínimo.

## 5. Impacto (clasificación según AGENTS.md)

`ROMPE_COMPATIBILIDAD`: cambia el formato, los nombres y la ubicación de los archivos del run, y los estados. Implica MAJOR en cada plugin y una nueva versión del estándar (propuesta: `STD-RUN-001`, separado de `STD-OKF-001`, que trata de documentos y no de runs). Afecta a los 16 `workflow.py`, a los `SKILL.md` de los orquestadores y a sus pruebas; no toca los documentos OKF ya generados.

## 6. Riesgos

- El cambio es amplio: se mitiga con adopción por fases y `migrate-run`.
- Un núcleo copiado puede desincronizarse: se mitiga con `sync_core.py --check` en las pruebas, igual que `sync_promote.py`.
- Unificar estados toca contratos de skills (p. ej. los registros YAML de kb con `condition`): hay que revisarlos en la fase correspondiente.
