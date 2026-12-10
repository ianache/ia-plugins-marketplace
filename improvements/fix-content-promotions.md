---
type: RCP
id: RCP-KB-GOV-001
title: "ReqSpec — Endurecimiento Epistémico, Anti-Ambigüedad y Gobernanza de Promoción en ia-plugins-marketplace"
description: "Especificación técnica de requisitos para eliminar opiniones sin respaldo, vacíos documentales y deriva post-aprobación en los plugins, skills y validadores de ia-plugins-marketplace bajo STD-OKF-001 y STD-RUN-001."
version: "1.0.0"
status: draft
owner: team:architecture
classification: internal
product: IAP-KBM
pack: core-governance
skill: spec-driven-authoring
tags: [reqspec, okf, governance, claude-code, codex, anti-ambiguity, ci-cd]
generated:
  by: human:ianache
  at: "2026-12-09T20:49:00-05:00"
sources:
  - id: std-okf-001
    resource: plugins/STD-OKF-001-v0.4.0-stable.md
    title: "STD-OKF-001 — Perfil COMSATEL de metadatos Markdown (v0.4.0-stable)"
  - id: std-run-001
    resource: plugins/STD-RUN-001-v0.1.0.md
    title: "STD-RUN-001 — Contrato de run de los orquestadores (v0.1.0)"
  - id: req-orch
    resource: plugins/requirements-engineering/skills/af-requirements-orchestrator/SKILL.md
    title: "af-requirements-orchestrator SKILL.md (v0.10.0)"
  - id: val-okf
    resource: plugins/requirements-engineering/scripts/validate_okf.py
    title: "Validador STD-OKF-001 (validate_okf.py)"
  - id: okf-promote
    resource: plugins/scripts/okf_promote_block.py
    title: "Bloque común de promoción y degradación OKF (okf_promote_block.py)"
---

# ReqSpec: Gobernanza Epistémica y Anti-Ambigüedad en `ia-plugins-marketplace`

## 1. Contexto y Problema a Resolver

### 1.1 Situación Actual
El catálogo `github.com/ianache/ia-plugins-marketplace` (compatible con Claude Code en `.claude-plugin/marketplace.json` y Codex en `.agents/plugins/marketplace.json`) gobierna la producción colaborativa de Bases de Conocimiento (KB) de producto bajo **STD-OKF-001 v0.4.0-stable** y **STD-RUN-001 v0.1.0** [^std-okf-001] [^std-run-001].

Actualmente, aunque existen los mecanismos estructurales de orquestación (`G0..Gn`), validación de esquema (`validate_okf.py`) y promoción de estado (`okf_promote_block.py`), se presentan brechas operativas que permiten la publicación de documentos con opiniones no respaldadas, ambigüedades, secciones vacías y desalineación entre capas (Negocio, Requisitos, Arquitectura, UX/UI, Web/Micro-UI, Mobile, BFF, Microservicios, Datos y QA):

1. **Promoción sin bloqueo epistémico en `okf_promote_block.py`:** `okf_promote()` ejecuta `okf_set_status(f, 'stable')` y `okf_null_condition(f)` sin evaluar si `x-condition` contiene estados bloqueantes (`has-assumptions`, `incomplete`, `conflict-detected`) ni si el cuerpo tiene vacíos o fuentes en `draft` [^okf-promote].
2. **Validación meramente sintáctica en `validate_okf.py`:** Solo comprueba que el cuerpo Markdown no esté vacío (`s[m.end():].strip()`), permitiendo encabezados sin contenido, filas de tabla vacías, marcadores `TBD`/`TODO`/`por definir`, fuentes `sources: []` sin justificación estricta y ausencia de citas granulares `[^id]` [^val-okf].
3. **Permisividad en sesiones HITL de los `SKILL.md`:** Los skills especialistas no aíslan las opiniones o suposiciones expresadas por los colaboradores durante la interacción en Anthropic Cloud, mezclándolas como especificaciones normativas.
4. **Puerta trasera en gates de entrada (`G2` / upstream):** Los orquestadores permiten aprobar gates de entrada sin línea base `stable` (`business-knowledge`), propagando definiciones no validadas hacia requisitos, diseño de componentes y pruebas [^req-orch].
5. **Ausencia de verificación de deriva (`okf_drift`) en CI/CD:** La mutación post-aprobación de documentos `stable` solo se detecta si alguien vuelve a ejecutar localmente el script del orquestador [^req-orch] [^okf-promote].

### 1.2 Alcance del Cambio
Esta especificación cubre las modificaciones requeridas en el repositorio `ia-plugins-marketplace` y su propagación hacia los repositorios de KB de producto:
* **Núcleo de scripts compartidos (`plugins/scripts/`):** `okf_promote_block.py`, `validate_okf.py`, `run_core.py`, `sync_promote.py` y `sync_core.py`.
* **Reglas globales y plantillas de skills:** `CLAUDE.md` raíz, todos los orquestadores (`*-orchestrator/SKILL.md`) y los skills especialistas productores de documentos OKF.
* **Estándares normativos internos:** Actualización de `STD-RUN-001` (de `0.1.0` a `0.2.0`) y `STD-OKF-001` (reglas operativas de `x-condition` y citas `[^id]`).
* **Pipeline de verificación en KB de producto:** Workflow de Merge/Pull Request (`QAR` automatizado) en GitLab CI / GitHub Actions.

---

## 2. Requisitos Funcionales (RF)

### RF-01: Bloqueo de Promoción a `stable` en `okf_promote_block.py`
* **Descripción:** La función `okf_promote(ws, files, force=False)` en `plugins/scripts/okf_promote_block.py` debe ejecutar una verificación determinista (`okf_check_promotable(ws, path)`) usando exclusivamente biblioteca estándar de Python antes de cambiar `status` a `stable` o limpiar `x-condition` [^okf-promote].
* **Criterios de Aceptación:**
  * **CA-01.1:** Si `x-condition` en el frontmatter tiene cualquiera de los valores bloqueantes (`has-assumptions`, `incomplete`, `conflict-detected`, `waived-upstream`, `not_ready`, `not-ready`, `blocked`, `conditional`), `okf_promote()` lanza `ValueError` detallando el archivo y la condición bloqueante, sin modificar el archivo.
  * **CA-01.2:** Si el cuerpo (excluyendo bloques de código ` ``` `) contiene la sección `## Supuestos y Brechas Pendientes de Evidencia`, encabezados Markdown sin contenido, filas de tabla completamente vacías (`| | |`) o marcadores (`TBD`, `TODO`, `FIXME`, `XXX`, `por definir`, `pendiente de definir`, `???`, `[completar]`, `[pendiente]`), `okf_promote()` bloquea la promoción.
  * **CA-01.3:** Si `sources: []` está vacío en un tipo documental distinto de `SOL` o `ADR`, o si alguna ruta local declarada en `sources[].resource` no existe en `ws` o tiene `status != stable`, `okf_promote()` bloquea la promoción.
  * **CA-01.4:** El parámetro `force=True` solo puede ser invocado explícitamente por un actor `human:<id>` mediante un comando registrado en el historial de `gates.yaml` con justificación obligatoria.
  * **CA-01.5:** Tras actualizar `plugins/scripts/okf_promote_block.py`, la ejecución de `python plugins/scripts/sync_promote.py` debe propagar el bloque actualizado a todos los plugins del marketplace sin errores.

### RF-02: Validación Estricta de Calidad Epistémica y Trazabilidad en `validate_okf.py`
* **Descripción:** Consolidar `validate_okf.py` en `plugins/scripts/validate_okf.py` (sincronizado a cada plugin) incorporando el flag `--strict-kb` y `--workspace <ruta>` además de `--publication` [^val-okf].
* **Criterios de Aceptación:**
  * **CA-02.1 (Taxonomía `x-condition`):** Validar que en estado `draft`, `x-condition` (si existe y no es `null`) pertenezca al conjunto controlado: `{clean, has-assumptions, incomplete, conflict-detected, waived-upstream}`. En estados `stable` o `deprecated`, exigir `x-condition: null` (o ausencia de la clave) [^std-okf-001].
  * **CA-02.2 (Regla de `status` en cuerpo):** Rechazar cualquier documento cuyo cuerpo (fuera de bloques de código) contenga declaraciones explícitas de estado (`**Status:** ...`, `status: ...`, o columnas `| Status |`) conforme a `STD-OKF-001` [^std-okf-001].
  * **CA-02.3 (Citas granulares `[^id]`):** Verificar que todo identificador `[^id]` citado en el cuerpo exista en `sources[].id`, y que en modo `--strict-kb` o `--publication` todo documento con `sources[].id` declarado utilice al menos una cita `[^id]` en el cuerpo.
  * **CA-02.4 (Contratos por tipo documental):** Exigir metadatos y trazabilidad mínima (`sources[]` o `related[]` no vacíos) para los tipos de arquitectura, diseño de componentes y QA:
    * `AGG`, `VO`, `EVT`, `ENT`: `bounded_context_id` obligatorio.
    * `FDT`, `SVC`: `service_id`, `bounded_context_id`, `pack`, `skill` y referencias trazables.
    * `ASIS`, `IMP`, `HCB`: `service_id`, `pack`, `skill` y referencias trazables.
    * `WEB`, `MOB`, `HOF`: `product`, `pack`, `skill` y referencias trazables a especificaciones UX/UI (`SCR`, `CMP`, `TKN`, `FLW`) o contratos `API`.
    * `QTD`, `QTE`, `AT`: `pack`, `skill` y trazabilidad hacia `US`/`TSN`/`TC` en estado `stable`.
  * **CA-02.5 (Verificación en publicación):** En modo `--publication` con `status: stable`, exigir que `verified` sea una lista no vacía con entradas válidas `{by, at}` [^val-okf].

### RF-03: Compuertas de Calidad en el Ciclo de Vida del Orquestador (`run_core.py` y `workflow.py`)
* **Descripción:** Integrar las validaciones estrictas dentro de las transiciones de estado definidas en `STD-RUN-001` (`complete`, `propose-gate`, `approve-gate` y `check`) [^std-run-001].
* **Criterios de Aceptación:**
  * **CA-03.1 (`complete` / `propose-gate`):** Ninguna tarea puede pasar a `DONE` ni un gate a `PROPOSED` si alguno de sus `outputs[]` falla `validate_okf(..., strict_kb=True, workspace_root=ws)`. Si el único defecto es `x-condition: has-assumptions`, el run debe registrar la tarea en estado `BLOCKED` con motivo explícito de supuestos sin resolver.
  * **CA-03.2 (`approve-gate`):** Antes de llamar a `okf_promote()`, `approve-gate` debe verificar que todos los artefactos del gate pasen `validate_okf(..., publication=False, strict_kb=True, workspace_root=ws)` y que todos los documentos OKF referenciados en sus `sources[]` estén en `status: stable`.
  * **CA-03.3 (`check --ci`):** Incorporar el modo `--ci` en `run_core.py check` para escanear todas las carpetas declaradas en `pathmap.json` dentro de un repositorio de KB, detectando:
    1. Documentos con `status: stable` cuyo `sha256` difiere del registrado en `gates.yaml -> artifacts[]` (reutilizando `okf_drift()`) [^okf-promote].
    2. Documentos con `status: stable` que no figuran en ningún `gates.yaml` aprobado del workspace.
    3. Referencias cruzadas rotas o apuntando a documentos `deprecated` o `draft`.

### RF-04: Protocolo Epistémico y Anti-Ambigüedad en `CLAUDE.md` y `SKILL.md`
* **Descripción:** Establecer reglas obligatorias en el arnés (Anthropic Cloud / Claude Code / Codex) para que los agentes productores separen hechos verificables de opiniones durante la sesión Human-in-the-Loop (HITL).
* **Criterios de Aceptación:**
  * **CA-04.1 (Aislamiento de opiniones/supuestos):** Todo skill productor que reciba definiciones del usuario sin respaldo en un documento OKF `stable` o evidencia en `tasks/<Tx>/evidence/` tiene prohibido redactarlas como requisitos, reglas de negocio o contratos definitivos. Debe aislarlas bajo `## Supuestos y Brechas Pendientes de Evidencia` y fijar `x-condition: has-assumptions`.
  * **CA-04.2 (Prohibición de vacíos y `TBD`):** Los skills especialistas deben detener la emisión del archivo Markdown si falta información para completar una sección obligatoria de su plantilla, devolviendo al usuario una lista puntual de preguntas bloqueantes en lugar de emitir secciones vacías o `TBD`.
  * **CA-04.3 (Herencia de riesgo en orquestadores):** En todos los `*-orchestrator/SKILL.md` (empezando por `business-knowledge`, `requirements-engineering` y `architecture`), si se autoriza continuar sin una línea base `stable` previa (excepción en gate de entrada como G2), el orquestador debe propagar `x-condition: waived-upstream` a todos los contratos de tarea generados, impidiendo su promoción a `stable` hasta que se cierre la brecha aguas arriba [^req-orch].

### RF-05: Compuerta Automatizada en CI/CD de Repositorios de KB (`QAR` Gate)
* **Descripción:** Proveer una plantilla estándar de pipeline (`.gitlab-ci.yml` y `.github/workflows/kb-quality-gate.yml`) en `ia-plugins-marketplace` para ser instalada en los repositorios de KB de cada producto.
* **Criterios de Aceptación:**
  * **CA-05.1:** Ejecutar `validate_okf.py --publication --strict-kb --workspace .` sobre todos los archivos `.md` añadidos o modificados en el Merge/Pull Request.
  * **CA-05.2:** Ejecutar `run_core.py check --ci --workspace .` para bloquear *merges* que alteren archivos `stable` sin haber ejecutado `reopen-gate` $\rightarrow$ `approve-gate`.
  * **CA-05.3:** Emitir un reporte estructurado en el MR listando por archivo: violaciones de esquema, citas `[^id]` faltantes, secciones vacías, supuestos abiertos y deriva de hashes `sha256`.

---

## 3. Requisitos No Funcionales (RNF)

* **RNF-01 (Cero dependencias externas adicionales):** `okf_promote_block.py` debe mantenerse 100% compatible con la biblioteca estándar de Python (`>= 3.10`) [^okf-promote]. `validate_okf.py` y `run_core.py` deben requerir únicamente `PyYAML` [^std-run-001] [^val-okf].
* **RNF-02 (Compatibilidad Dual Marketplace):** Todos los cambios en scripts, plantillas y skills deben pasar `claude plugin validate .` y mantener sincronizados `.claude-plugin/marketplace.json` y `.agents/plugins/marketplace.json`.
* **RNF-03 (Rendimiento en CI/CD):** La ejecución de `validate_okf.py --strict-kb` y `run_core.py check --ci` sobre una KB de hasta 500 documentos Markdown debe completarse en menos de 10 segundos.
* **RNF-04 (Retrocompatibilidad de Runs Existentes):** Los runs ya cerrados antes de esta actualización no deben invalidarse retroactivamente salvo que se reabra un gate (`reopen-gate`) o se modifique un archivo `stable` registrado en `gates.yaml` [^req-orch].

---

## 4. Plan de Implementación por Oleadas (Sin Frenar Entregas)

| Oleada | Alcance Técnico | Archivos / Plugins Impactados | Criterio de Salida |
| :--- | :--- | :--- | :--- |
| **Oleada 1: Núcleo y Candados** | Implementar `okf_check_promotable` en `okf_promote_block.py`, modo `--strict-kb` en `validate_okf.py` y `check --ci` en `run_core.py`. Actualizar `STD-RUN-001` a `v0.2.0`. | `plugins/scripts/*`, `plugins/STD-RUN-001-*.md`, `plugins/STD-OKF-001-*.md` | Tests unitarios en `plugins/scripts/tests/` pasando al 100% y scripts propagados con `sync_promote.py` / `sync_core.py`. |
| **Oleada 2: Raíz de Conocimiento** | Inyectar gobernanza epistémica en `CLAUDE.md` y actualizar orquestadores y skills de la tríada raíz. | `CLAUDE.md`, `business-knowledge`, `requirements-engineering`, `architecture` | Nuevos documentos `BR`, `IMD`, `TRM`, `RCP`, `US`, `ADR`, `C4` emitidos con citas `[^id]` y cero secciones vacías. |
| **Oleada 3: Diseño y Construcción** | Actualizar skills de diseño de componentes (`UXR`, `FLW`, `SCR`, `CMP`, `TKN`, `HOF`, `WEB`, `MOB`, `SVC`, `FDT`, `HCB`, `LDM`) exigiendo insumos `stable`. | `ux-ui`, `web-platform`, `mobile`, `ddd`, `microservice`, `data-modeling`, `infra` | Contratos `HOF` y `HCB` verificados contra fuentes `stable` antes de pasar a desarrollo. |
| **Oleada 4: QA y Cierre en CI** | Actualizar skills de pruebas (`QFA`, `QTD`, `QTP`, `TSN`, `QTE`, `AT`, `EVD`) y activar el pipeline bloqueante en repositorios de KB. | `qa`, `ssp-closure`, `.gitlab-ci.yml` / `.github/workflows/` | Merge Requests bloqueados automáticamente ante `x-condition` abierto, vacíos o deriva de `sha256`. |

---

## 5. Estrategia de Verificación y Pruebas del Catálogo

Para validar la implementación en `ia-plugins-marketplace` antes de liberar la nueva versión del marketplace:

1. **Suite de Pruebas Unitarias (`plugins/scripts/test_governance_gates.py`):**
   * *Caso 1:* Intentar `okf_promote()` sobre un archivo `US` con `x-condition: has-assumptions` $\rightarrow$ Debe lanzar `ValueError` y conservar `status: draft`.
   * *Caso 2:* Intentar `validate_okf(..., strict_kb=True)` sobre un `FDT` con encabezado `## Interacciones Hexagonales` vacío o con `TBD` $\rightarrow$ Debe retornar error de conformidad.
   * *Caso 3:* Intentar `validate_okf(..., strict_kb=True)` sobre un `WEB` o `MOB` cuyo `sources[0].resource` apunta a un `HOF` en `status: draft` $\rightarrow$ Debe fallar indicando que la fuente no es `stable`.
   * *Caso 4:* Modificar 1 byte en un archivo `stable` registrado en `gates.yaml` sin ejecutar `reopen-gate` y correr `run_core.py check --ci` $\rightarrow$ Debe reportar deriva de `sha256` y salir con código distinto de `0`.
2. **Validación de Integridad del Marketplace:**
   * Ejecutar `python plugins/scripts/test_pathmap_cubre_salidas.py` [^std-run-001] y `claude plugin validate .` sobre todos los paquetes.