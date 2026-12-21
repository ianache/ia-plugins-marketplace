---
name: ux-requirements-analyzer
description: Usar cuando User Stories y reglas de negocio deban analizarse para producir UX Requirements (UXR-*) y preguntas abiertas, sin inventar respuestas a vacíos.
metadata:
  version: "0.2.1"
---

# ux-requirements-analyzer

## Purpose
Analizar requisitos UX sin inventar respuestas a vacíos.

## Course
UX-101

## Input contract
- Input: User Stories y reglas de negocio
- MUST receive a governed Context Pack or canonical source artifacts.
- MUST distinguish facts, assumptions, open questions, and human decisions.
- MUST NOT silently resolve missing business information.

## Output contract
- Output: documento `UXR` + preguntas abiertas (preguntas transitorias permanecen en el payload operativo cuando no son artefactos conceptuales).
- Documentos Markdown cumplen STD-OKF-001 v0.4.0-stable y usan el tipo `UXR` aprobado.
- New or modified concepts start with `ciclo de vida: draft`.
- The skill MUST set `generated.by` to its own actor/version.
- The skill MUST NOT set or fabricate `verified`.
- Open questions MUST be explicit.

## Workflow
1. Validate required inputs and provenance.
2. Extract relevant constraints and traceability links.
3. Generate candidate output(s).
4. Critique against UX requirements, acceptance criteria, accessibility, and Design System where applicable.
5. Produce draft OKF concepts and a concise change summary.
6. Stop for human review when a decision, ambiguity, or conflict requires judgment.

## Guardrails
- Never treat generated UI as approved merely because it renders.
- Never invent user research, business rules, accessibility evidence, or approvals.
- Preserve lineage to upstream US/UXR/FLW/SCR/CMP/AC concepts.
- Prefer semantic design tokens over raw visual values.
- External-tool exports are references, not the canonical knowledge artifact.

## Quality checks
- Required sources exist.
- Traceability links are resolvable.
- No critical open question is hidden.
- Output is reproducible from recorded context.
- Human verification remains pending unless supplied by a human workflow.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill genera especificaciones UX que dependen de línea base de requirements-engineering. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Definition of Done
The skill output is ready for human review, is traceable to its sources, and can be added to the UX/UI OKF bundle without losing provenance.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
