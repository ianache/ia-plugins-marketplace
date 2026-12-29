---
name: accessibility-reviewer
description: Usar cuando una especificación (SCR-*), HTML o nodo Figma deba evaluarse contra WCAG 2.2 AA y registrar hallazgos sin autocorregir decisiones de producto; también cuando el gate DESIGN_READY_FOR_DEV necesite el informe de accesibilidad de un SCR.
metadata:
  version: "0.2.1"
---

# accessibility-reviewer

## Purpose
Evaluar WCAG 2.2 AA y registrar hallazgos sin autocorregir decisiones de producto. Su informe, identificado por SCR, es precondición del gate `DESIGN_READY_FOR_DEV`.

## Input contract
- Especificación (SCR), HTML o nodo Figma, e identificación del SCR revisado.
- MUST receive a governed Context Pack or canonical source artifacts.
- MUST distinguish facts, assumptions, open questions, and human decisions.

## Output contract
- Informe de conformidad `CFR` (ID de informe `ARP-*`), STD-OKF-001 v0.4.0-stable, `ciclo de vida: draft`; `generated.by` identifica este skill; nunca `verified`.
- Frontmatter legible por máquina:
  ```yaml
  a11y_review: {screen: SCR-021, target: spec | html | figma-node, result: pass | fail | inconclusive, requirements_checked: [WCAG-2.2-AA, …]}
  ```
- `pass` solo si el criterio se **evaluó** y se cumplió; lo no evaluable es `inconclusive` y pregunta abierta. Cada hallazgo cita criterio, SCR y evidencia.

## Preconditions
El SCR existe y declara `a11y_requirements`. Sin ellos: `BLOCKED` (`MISSING_ACCESSIBILITY_REQUIREMENT`); se pide a `ui-spec-writer`.

## Invariants
- No inventa evidencia de accesibilidad ni la afirma por lo que dice una herramienta (p. ej. el texto "WCAG AA" de Stitch no es evidencia).
- No corrige el diseño ni decide producto; propone y registra.

## Workflow
1. Validar entradas; identificar el SCR y el objetivo (spec/HTML/Figma).
2. Revisar contraste, foco, teclado, nombres accesibles, errores, objetivos táctiles, reflow y estados.
3. Registrar hallazgos y `a11y_review`; un `fail` o `inconclusive` queda visible.
4. Actualizar `index.md`/`changelog.md`; revisión humana.

## Quality gates
Informe por SCR con `result` explícito; `DESIGN_READY_FOR_DEV` exige `pass` para cada SCR del alcance.

## Failure / blocking behavior
`BLOCKED` si no hay SCR, objetivo accesible o `a11y_requirements`. Un `fail` hace fallar el gate (`MISSING_ACCESSIBILITY_REQUIREMENT`).

## Downstream consumers
`ux-development-handoff` (gate), `figma-design-validator`, Development Context Pack.

## Must NOT
- DO NOT INVENT MISSING INFORMATION.
- PRESERVE IDS AND PROVENANCE. HUMAN DECISIONS MUST REMAIN EXPLICIT.
- No fabricar `verified` ni aprobaciones; no marcar `pass` sin evaluar.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill genera especificaciones UX que dependen de línea base de requirements-engineering. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Definition of Done
Informe por SCR con `a11y_review` legible, hallazgos con evidencia, vacíos como preguntas abiertas y revisión humana pendiente.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
