---
type: STD
title: Contrato de consultas de conocimiento (KQ)
description: Registro común de consultas sobre la KB para todos los colaboradores, con enrutamiento por owner, disposiciones y trazabilidad Git (v0.1.0)
id: STD-KQ-001
version: "0.1.0"
status: draft
owner: team:architecture
classification: internal
tags: [consultas, kq, km, trazabilidad, owner, gobernanza]
generated:
  by: process:standard-authoring
  at: "2026-12-20T21:45:00-05:00"
sources:
  - id: std-okf
    resource: plugins/STD-OKF-001-v0.4.0-stable.md
    title: STD-OKF-001 v0.4.0
  - id: std-run
    resource: plugins/STD-RUN-001-v0.2.0.md
    title: STD-RUN-001 v0.2.0
  - id: owners
    resource: plugins/owners-registry.yaml
    title: Registro canónico de responsables
  - id: kqr
    resource: plugins/kb-quality-consistency-assurance/skills/kb-question-resolver/references/contract.md
    title: Contrato de kb-question-resolver
---
# STD-KQ-001 v0.1.0 — Contrato de consultas de conocimiento (KQ)

Norma el **registro KQ**: la consulta que cualquier colaborador (persona o agente) hace sobre uno o más documentos de una KB OKF mientras produce otro artefacto. Es un **registro operativo YAML sin `type` OKF** (clase 2 del modelo KM), igual que los registros de run de `STD-RUN-001`. Los documentos de dominio siguen regidos por `STD-OKF-001` v0.4.0.

El registro KQ es un **canal común**, no un flujo QA→AF: cualquier rol pregunta sobre cualquier documento, y responde el `owner` del documento consultado.

## 1. Alcance

| Incluye | No incluye |
|---|---|
| Consultas de QA, análisis funcional, negocio, arquitectura, liderazgo técnico, DBA, desarrollo, infraestructura, UX y gestión | Defectos de software (van al flujo `DEFECT` de QA) |
| Consultas emitidas por skills (AMB-* de QA, preguntas de agentes) y por personas | Cambios de KB sin consulta previa (van directo por rama `knowledge/*`) |
| Enrutamiento, respuesta, disposición, impacto y cierre | Publicación automática: el cierre nunca escribe en `main` |

## 2. Relación con lo que ya existe

KQ no sustituye piezas existentes: las une con un solo identificador.

| Pieza existente | Repo | Papel en KQ |
|---|---|---|
| `question.yaml`, `answer-candidates.yaml`, `answer-hil.yaml`, `answer-impact-report.md` de `kb-question-resolver` | marketplace | `question.yaml` pasa a ser una **proyección** del KQ (§9). Las candidatas y el informe de impacto se enlazan desde el KQ, no se copian |
| AMB-* y TC `BLOCKED_CLARIFICATION` de `qa-test-design` | marketplace | Cada AMB-* emite un KQ; el TC guarda `kq_ref` y vuelve a evaluarse al cerrar el KQ |
| `git_provenance()` de `iap_kbm_core` (R4) | marketplace | Rellena `origin_task.git` (repo, rama, SHA, `dirty`, `path_in_repo`) |
| `owners-registry.yaml` y `check_owners.py` (R2) | marketplace | Resuelve `owner` → equipo canónico → `access_profile`/grupo Keycloak para notificar |
| `provenance` de `search_knowledge` / `get_knowledge_artifact` | kb-okf-services | Rellena `subjects[]` (`source_id`, `branch`, `commit_sha`, `path`) sin transformación |
| G5 Change Impact y reglas `IMP-*` | marketplace | Obligatorio en disposición `contradiction` y en `gap` que toca documentos `stable` |
| `architecture-decision-governor` | marketplace | Abre el ADR en disposición `technical_decision` |
| ACS de cikg (SHA fijado por KB) | cikg | Un KQ emitido desde un ACS usa el SHA fijado como `subjects[].commit_sha` |

## 3. Registro KQ v1

Archivo YAML UTF-8, una consulta por registro. Fechas ISO 8601 con offset. Actores: `human:<id>` o `process:<plugin>/<skill>@<version>` para agentes. Equipos: id canónico `team:<id>` del registro de responsables. El esquema verificable está en `plugins/kq/kq-v1.schema.json` y hay dos ejemplos válidos en `plugins/kq/examples/`. Los SHA, versiones e ids siempre van entre comillas: YAML lee un SHA solo de dígitos como número.

### 3.1 Bloques y campos

| Bloque | Campo | Req. | Semántica |
|---|---|---|---|
| raíz | `kq_version` | Oblig. | `"1.0"` |
| raíz | `id` | Oblig. | `KQ-<AAAAMMDD>-<6 hex>`; estable, lo genera el emisor sin contador central |
| raíz | `title` | Oblig. | Una línea, para listas y notificaciones |
| atención | `state` | Oblig. | `open`, `in_response`, `disposed`, `closed`, `withdrawn` (§5) |
| atención | `priority` | Oblig. | `low`, `normal`, `high`, `critical` |
| atención | `blocking` | Oblig. | `true` si la tarea origen no puede seguir sin respuesta |
| atención | `due` | Opc. | Fecha comprometida; `null` si no hay |
| atención | `created_at`, `updated_at` | Oblig. | Fechas del registro |
| `asked_by` | `actor` | Oblig. | Quién formula la consulta |
| `asked_by` | `on_behalf_of` | Cond. | `human:<id>` responsable; **obligatorio si `actor` es `process:` y `blocking: true`** |
| `asked_by` | `role` | Oblig. | Rol del registro de responsables (`qa`, `analista-funcional`, `arquitecto`, `lider-tecnico`, `dba`, `developer`, `infra`, `negocio`, `ux`, `ui`, `project-manager`…) |
| `asked_by` | `team` | Oblig. | Equipo canónico del que pregunta |
| `asked_by` | `plugin`, `skill`, `run_id` | Cond. | Obligatorios si la consulta nace en un run |
| `subjects[]` | (≥1 elemento) | Oblig. | Documentos consultados, **tal como se leyeron** |
| `subjects[]` | `primary` | Oblig. | Exactamente un sujeto con `true`: el documento donde surge la duda |
| `subjects[]` | `repository`, `source_id` | Oblig. / Opc. | URL del repo de la KB (sin credenciales); `source_id` de kb-mcp si se leyó por MCP |
| `subjects[]` | `branch`, `commit_sha` | Oblig. | Rama y SHA completo (40 hex) del snapshot leído |
| `subjects[]` | `path`, `artifact_id`, `type`, `version` | Oblig. | Ruta en el repo e identidad OKF del documento |
| `subjects[]` | `status`, `x_condition` | Oblig. | Valores del frontmatter en ese SHA (`x_condition` `null` si no aplica) |
| `subjects[]` | `owner`, `classification` | Oblig. | Valores del frontmatter en ese SHA, sin normalizar |
| `subjects[]` | `section` | Opc. | Ancla o encabezado; `excerpt_sha256` del pasaje citado |
| `subjects[]` | `retrieved_via` | Oblig. | `kb-mcp` o `checkout` |
| `subjects[]` | `vigente` | Oblig. | Calculado por la regla de vigencia (§3.2) |
| `origin_task` | `artifact_ref`, `artifact_type` | Oblig. | Artefacto que se estaba produciendo (TC, UOW, PDM, ADR, IaC, código…) |
| `origin_task` | `git` | Cond. | Salida de `git_provenance()` del workspace de trabajo; obligatorio si hay run |
| `origin_task` | `blocked_items` | Opc. | IDs bloqueados (p. ej. TC en `BLOCKED_CLARIFICATION`) |
| `question` | `text` | Oblig. | La pregunta, autocontenida |
| `question` | `suspected_kind` | Oblig. | Hipótesis del que pregunta: `ambiguity`, `missing`, `inconsistency`, `decision`, `other`. **No es la disposición** |
| `question` | `evidence[]` | Opc. | `{path, commit_sha, location, excerpt, sha256}` como en `question-research.yaml` |
| `question` | `candidates_ref` | Opc. | Ruta a `answer-candidates.yaml` de `kb-question-resolver` |
| `routing` | `owner` | Oblig. | Equipo canónico responsable, resuelto por §4; `null` solo con `owner_resolution: unresolved` |
| `routing` | `owner_resolution` | Oblig. | `canonical`, `alias`, `steward`, `unresolved` |
| `routing` | `assignee` | Opc. | `human:<id>` que toma la consulta |
| `routing` | `consulted[]` | Opc. | Otros equipos que deben opinar (owners de sujetos secundarios) |
| `routing` | `notify[]` | Oblig. | Equipos a notificar (incluye `owner`, `consulted` y el equipo del que pregunta) |
| `routing` | `reassignments[]` | Opc. | `{from, to, by, at, reason}` |
| `answer` | `text`, `answered_by`, `answered_at` | Cond. | Obligatorios desde `disposed`; `answered_by` siempre `human:` |
| `answer` | `evidence[]` | Opc. | Pasajes que sostienen la respuesta |
| `disposition` | `kind` | Cond. | Obligatorio desde `disposed`: `clarification`, `gap`, `contradiction`, `technical_decision`, `out_of_scope` (§6) |
| `disposition` | `rationale`, `decided_by`, `decided_at` | Cond. | `decided_by` siempre `human:` |
| `disposition` | `provisional_answer` | Opc. | Respuesta para avanzar mientras se cierra un `gap`; obliga a `x-condition: has-assumptions` en lo que se produzca con ella |
| `impact` | `documents[]` | Cond. | `{path, artifact_id, classification}` con las clases de `impact-rules.md` (`SIN_IMPACTO`, `ACTUALIZAR`, `REVISAR_HUMANO`, `CONFLICTO`) |
| `impact` | `artifacts[]`, `report_ref`, `gate_ref` | Cond. | Artefactos derivados afectados, `answer-impact-report.md` y `answer-impact-gate.yaml` |
| `closure` | `resolution.kind` | Cond. | `none`, `okf_change`, `adr`, `external` |
| `closure` | `resolution.branch`, `change_request`, `merge_commit_sha` | Cond. | Rama `knowledge/<kq-id>-<tema>`, URL del MR/PR y SHA del merge en `main` |
| `closure` | `resolution.documents[]` | Cond. | `{artifact_id, version, status}` resultantes |
| `closure` | `closed_by`, `closed_at` | Cond. | `human:` o `process:` solo si la verificación de cierre (§7.3) pasó |
| `visibility` | `classification` | Oblig. | La más restrictiva de `subjects[].classification` (§8) |
| `external_ref` | `provider`, `url`, `iid` | Opc. | Issue de GitLab o GitHub que hospeda el registro (§10) |
| `history[]` | `{at, by, event, from, to, note}` | Oblig. | Append-only; un evento por transición, reasignación o cambio de disposición |

### 3.2 Regla de vigencia del sujeto

`vigente: true` solo si el documento tiene `status: stable` **y** su `commit_sha` es alcanzable desde `main`. Un `stable` en una rama no fusionada es "aprobado, no publicado" y lleva `vigente: false`. Una consulta sobre un documento no vigente es válida, pero el `owner` debe saberlo: la notificación lo indica.

## 4. Enrutamiento por owner

1. **Leer** `owner` del frontmatter de cada sujeto **en su `commit_sha`** (no en HEAD).
2. **Normalizar** con `owners-registry.yaml`: id canónico → `owner_resolution: canonical`; alias → id canónico con `owner_resolution: alias` (y un aviso para migrar el documento).
3. **Responsable principal** = owner normalizado del sujeto `primary: true`.
4. **Consultados** = owners normalizados de los demás sujetos, sin repetir el principal. En `contradiction` todos los consultados deben registrar postura antes de disponer.
5. **Sin owner resoluble**: se usa el `steward` de la KB (`catalog/kq-routing.yaml`, clave `steward: team:<id>`) con `owner_resolution: steward`. Si tampoco existe, `owner: null`, `owner_resolution: unresolved` y el registro no puede pasar de `open` (fail-closed).
6. **Notificación**: `access_profile` del equipo en el registro = grupo/rol de cliente en Keycloak. El adaptador notifica a ese grupo; no se notifica a personas por nombre salvo `assignee`.
7. **Reasignación**: solo el `owner` vigente o el `steward` reasignan, con motivo; queda en `reassignments[]` y `history[]`.
8. **Autoconsulta**: si el equipo que pregunta es el owner, el registro igual se crea (deja rastro de la decisión) y puede disponerse en el mismo acto.
9. **Disposición `technical_decision`**: el responsable pasa a `team:architecture` salvo que el registro de responsables delegue el tipo de decisión en otro equipo; el owner original queda en `consulted`.

Ejemplos con el registro actual: un developer pregunta sobre un `PDM` con `owner: team:data` → alias → `team:data-architecture` (DBA), no AF. Un QA pregunta sobre una `US` con `owner: team:requirements` → AF.

## 5. Estados

```
open ──► in_response ──► disposed ──► closed
  │            │             ▲  │
  └──► withdrawn ◄┘          │  └──► (reapertura) open
                             └─ cambio de disposición (con evento)
```

| Transición | Quién | Condición |
|---|---|---|
| `open → in_response` | owner, assignee o steward | `routing.owner` no nulo |
| `in_response → disposed` | `human:` del equipo owner | `answer` y `disposition` completos; en `contradiction`, postura de todos los `consulted` y `impact` con G5 evaluado |
| `disposed → closed` | `human:`, o `process:` si §7.3 pasa | Verificación de cierre según disposición (§7.3) |
| `open/in_response → withdrawn` | quien preguntó (o `on_behalf_of`) | Motivo en `history[]` |
| `closed → open` | owner o quien preguntó | Se revierte la resolución o aparece evidencia nueva; nuevo evento, mismo `id` |

## 6. Disposiciones

| `kind` | Cuándo | Efecto en la KB | Seguimiento obligatorio | Cierre (§7.3) |
|---|---|---|---|---|
| `clarification` (aclaración) | La KB ya responde; faltaba leerla o interpretarla | Ninguno | Ninguno. Señal: ≥3 aclaraciones sobre la misma sección sugieren mejorar redacción (métrica R11) | Al disponer, con `resolution.kind: none` |
| `gap` (brecha) | La KB no contiene la respuesta | Rama `knowledge/<kq-id>-<tema>`; documento nuevo o modificado vuelve a `draft` | Skill productora del tipo del documento; G5 si toca un `stable`. `provisional_answer` opcional para no bloquear | Merge a `main` y documento `stable` en el SHA del merge |
| `contradiction` (contradicción o cambio) | Dos pasajes son incompatibles, o lo que dice la KB debe cambiar | Igual que `gap`, sobre todos los documentos en conflicto | Postura de todos los `consulted`; `kb-question-resolver` fase 3 / `kb-change-impact-analyzer` (G5) **antes** del cambio; los artefactos derivados aprobados se marcan `at_risk` | Merge a `main`, documentos `stable` y artefactos `at_risk` revisados o aceptados por un humano |
| `technical_decision` (decisión técnica requerida) | No hay documento que pueda responder; hace falta decidir | ADR `draft` con `architecture-decision-governor` | El ADR referencia el KQ en `sources[]`; si la decisión cambia otros documentos, abre KQ hijos o un `okf_change` | ADR `stable` alcanzable desde `main` |
| `out_of_scope` (fuera de alcance) | No corresponde a esta KB, producto o versión | Ninguno | `rationale` y destino (`external_ref` o backlog) | Al disponer, con `resolution.kind: external` o `none` |

Reglas comunes:
- Solo un `human:` dispone. Una candidata de `kb-question-resolver` es insumo, nunca disposición.
- Cambiar de disposición después de `disposed` exige evento en `history[]` y repetir la verificación de la nueva.
- Un artefacto producido con `provisional_answer` lleva `x-condition: has-assumptions` hasta que el KQ cierre.

## 7. Trazabilidad

### 7.1 Tres anclas Git

| Ancla | Dónde | Responde a |
|---|---|---|
| Lo consultado | `subjects[].repository/branch/commit_sha/path/version` | ¿Contra qué revisión exacta se preguntó? |
| El trabajo | `origin_task.git` (de `git_provenance()`) y `asked_by.run_id` | ¿Qué se estaba produciendo, en qué repo y commit? |
| La resolución | `closure.resolution.branch/change_request/merge_commit_sha/documents[]` | ¿Qué cambio OKF, ADR o decisión lo cerró y en qué commit de `main`? |

### 7.2 Enlaces inversos

- El documento OKF modificado cita el KQ en `sources[]` (`resource: kq:<id>` o la URL del issue).
- La rama de conocimiento se nombra `knowledge/<kq-id>-<tema>` y el MR/PR menciona el `id`.
- El TC u otro artefacto bloqueado guarda `kq_ref: <id>` en su registro operativo (p. ej. `coverage-matrix.yaml`), nunca en el frontmatter.

### 7.3 Verificación de cierre

Un KQ con `gap`, `contradiction` o `technical_decision` se cierra solo si: `merge_commit_sha` es alcanzable desde `main`; cada documento en `resolution.documents[]` tiene en ese SHA la versión y `status: stable` declarados; y, en `contradiction`, ningún artefacto queda `at_risk` sin aceptación humana. Si algo falla, el KQ sigue en `disposed`.

### 7.4 Criterio de reconstrucción

Desde un registro KQ cerrado se debe poder responder, sin buscar en el chat: quién preguntó y en nombre de quién, contra qué commit, qué se respondió y quién decidió, qué disposición se tomó y qué commit de `main` lo cerró.

## 8. Visibilidad

`visibility.classification` = la clasificación más restrictiva de los sujetos (`public` < `internal` < `confidential` < `restricted`). El adaptador no publica el registro en un tracker con visibilidad más amplia que esa, y los extractos (`excerpt`) se omiten si la clasificación es `confidential` o `restricted` (queda solo `sha256` y ubicación).

## 9. Compatibilidad con `kb-question-resolver`

`question.yaml` v1.0 se deriva del KQ sin pérdida:

| `question.yaml` | KQ |
|---|---|
| `question_id` | `id` |
| `asked_by` | `asked_by.actor` |
| `question` | `question.text` |
| `context.task_ref` | `origin_task.artifact_ref` |
| `context.related_paths` | `subjects[].path` |
| `context.deadline` | `due` |
| `source_manifest.yaml` (`commit_sha`) | `subjects[primary].repository/branch/commit_sha` |

`answer-hil.yaml` alimenta `answer` y `disposition.decided_by`; el informe y el gate G5 se enlazan en `impact.report_ref` y `impact.gate_ref`.

## 10. Almacenamiento y adaptadores

El contrato es neutral. El registro YAML es la fuente de verdad lógica; el adaptador decide dónde vive. **Decisión (2026-12-20, responsable del estándar):** el adaptador por defecto es `issue` en el proyecto de la KB; `file` queda solo para KB sin tracker o sin acceso a su API.

| Adaptador | Dónde | Uso |
|---|---|---|
| `issue` (por defecto) | Issue en el proyecto de la KB del sujeto principal (GitLab para KB de producto, GitHub para repos KM). YAML completo en el cuerpo entre `<!-- kq:begin -->` y `<!-- kq:end -->` | Notificación y conversación nativas del tracker |
| `file` | `kq/<id>.yaml` en el repo de la KB, por MR/PR | Sin tracker o sin acceso a la API |
| copia de evidencia | `.iap_kbm/<plugin>/runs/<run-id>/questions/<id>/kq.yaml` del emisor | Snapshot al emitir; no es la fuente de verdad |

Etiquetas del adaptador `issue`: `kq`, `kq-state::<state>`, `kq-disp::<kind>`, `owner::<team-id>`, `kq-blocking` (GitLab usa etiquetas con ámbito `::`; GitHub, la misma cadena sin ámbito). La carpeta `kq/` y `.iap_kbm/` quedan fuera de la validación OKF y de la indexación de kb-mcp.

## 11. Validaciones

| ID | Regla |
|---|---|
| KQ-V01 | El registro cumple `kq-v1.schema.json` |
| KQ-V02 | Exactamente un sujeto `primary: true`; `commit_sha` de 40 hex en todos |
| KQ-V03 | `routing.owner` es id canónico del registro de responsables, o `null` con `unresolved` |
| KQ-V04 | `actor: process:` con `blocking: true` exige `on_behalf_of: human:` |
| KQ-V05 | Desde `disposed`: `answer` y `disposition` completos, con `decided_by` y `answered_by` `human:` |
| KQ-V06 | `contradiction`: `impact.gate_ref` presente y postura de cada `consulted` en `history[]` |
| KQ-V07 | `closed` con `gap`/`contradiction`/`technical_decision`: verificación §7.3 |
| KQ-V08 | `visibility.classification` igual a la más restrictiva de los sujetos |
| KQ-V09 | `history[]` crece en cada transición y nunca se reescribe |

## 12. Decisiones abiertas

1. Plazos por prioridad (SLA) y escalamiento al `steward` cuando vencen.
2. Si `technical_decision` debe poder delegarse a equipos distintos de arquitectura en el registro de responsables.
3. Umbral de aclaraciones repetidas que dispara una mejora de redacción.

## 13. Historial de versiones

| Versión | Estado | Cambio |
|---|---|---|
| 0.1.0 | draft | Primera versión: registro KQ v1, enrutamiento por owner, cinco disposiciones, tres anclas Git y adaptadores; `issue` en la KB como adaptador por defecto |
