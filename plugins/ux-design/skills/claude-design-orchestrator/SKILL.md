---
name: claude-design-orchestrator
description: Usar cuando haya que explorar y criticar alternativas de diseño en Claude Design para pantallas SCR-* de un flujo FLW-*, o cuando una decisión humana deba elegir entre Stitch y Figma.
metadata:
  version: "0.1.0"
---

# claude-design-orchestrator

## Purpose
Orquestar exploración y crítica en Claude Design conservando la decisión humana. Cada exploración cuelga de un FLW/SCR; su DD puede ser la decisión registrada que resuelve una divergencia Stitch↔Figma.

## Input contract
- UI Specification (SCR-* con `flow`) + UX Context Pack.
- MUST receive a governed Context Pack or canonical source artifacts.
- MUST distinguish facts, assumptions, open questions, and human decisions.

## Output contract
- Intent Brief + Alternatives + `Design Decision` (DD-*), OKF v0.2, `status: draft`, `generated.by: claude-design-orchestrator/1.1`, nunca `verified`.
- Intent Brief y DD llevan `flow: FLW-*` y `screens: [SCR-*]`. Un DD que elige entre Stitch y Figma lleva `decides:` (p. ej. `figma-governed`) y es el `decision_ref` del DTM.
- No registra proyectos Stitch ni referencias Figma (las escriben sus skills propietarios).

## Preconditions
Cada pantalla explorada existe como SCR con `flow` y requisitos. Sin SCR/FLW: `BLOCKED` (no explora).

## Invariants
- Las alternativas son exploración, no diseño gobernado.
- La elección entre alternativas es humana; el DD registra quién y por qué.

## Workflow
1. Validar entradas y provenance; leer SCR/FLW/UXR.
2. Redactar el Intent Brief y generar alternativas.
3. Críticar contra UXR, AC y accesibilidad.
4. Registrar el DD solo con la decisión humana; si hay divergencia Stitch↔Figma, indicar el SCR afectado (`STITCH_FIGMA_DIVERGENCE`).
5. Actualizar `index.md`/`changelog.md`; detenerse.

## Quality gates
Todo artefacto con FLW/SCR; decisiones humanas explícitas; sin pregunta crítica oculta.

## Failure / blocking behavior
`BLOCKED` sin SCR/FLW o sin decisor humano para un DD.

## Downstream consumers
`figma-design-validator` (decision_ref), `stitch-ui-generator`, `ux-development-handoff` (Design Decisions).

## Must NOT
- DO NOT INVENT MISSING INFORMATION.
- DO NOT CREATE ORPHAN DESIGN ARTIFACTS. DO NOT TREAT EXPLORATION DESIGN AS GOVERNED DESIGN.
- PRESERVE IDS AND PROVENANCE. HUMAN DECISIONS MUST REMAIN EXPLICIT.
- No decidir en nombre del humano ni fabricar aprobaciones.

## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere línea base upstream (p.ej., requirements-engineering, architecture-design o web-platform-design) sin `status: stable`, propagar `x-condition: waived-upstream` a todos los documentos OKF generados (specs de UI, flujos de usuario) y bloquear su promoción a `stable` hasta que se cierren las brechas. Registrar en `ledger.yaml` la decisión y justificación.

## Definition of Done
Intent Brief, alternativas y DD con lineage `FLW → SCR`, decisión humana explícita y revisión humana pendiente.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
