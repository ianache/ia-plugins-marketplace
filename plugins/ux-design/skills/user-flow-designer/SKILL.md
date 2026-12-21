---
name: user-flow-designer
description: Usar cuando los UX Requirements (UXR-*) deban convertirse en flujos de usuario con happy path, excepciones, permisos y estados, y haya que declarar qué pantallas (SCR-*) pertenecen a cada flujo.
metadata:
  version: "0.2.1"
---

# user-flow-designer

## Purpose
Construir flujos con happy path, excepciones, permisos y estados, y fijar la relación FLW ↔ SCR: todo Screen pertenece a un Flow.

## Course
UX-101

## Input contract
- UX Requirements (UXR-*) y su lineage US/AC.
- MUST receive a governed Context Pack or canonical source artifacts.
- MUST distinguish facts, assumptions, open questions, and human decisions.
- MUST NOT silently resolve missing business information.

## Output contract
- Documento `FLW` según STD-OKF-001 v0.4.0-stable, `ciclo de vida: draft`, autoría real en `generated.by`, nunca `verified`.
- Frontmatter: `id`, `requirements: [HU-*, UXR-*]`, `screens: [SCR-*]` (lista de pantallas del flujo; `screens: []` + pregunta abierta si aún no existen).
- El flujo identifica pasos y estados; **no** define el layout (eso es `ui-spec-writer`).

## Preconditions
Cada UXR de entrada tiene US/AC resolubles. Si no, `BLOCKED` (`MISSING_REQUIREMENT_LINEAGE`).

## Invariants
- FLW → SCR y SCR → FLW coinciden: cada SCR listado declara `flow:` con este FLW (lo verifica `ui-spec-writer` y el preflight).
- Excepciones, permisos y estados del flujo son explícitos; los vacíos son preguntas abiertas.

## Workflow
1. Validar entradas y provenance; extraer UXR/AC/reglas.
2. Diseñar happy path, excepciones, permisos y estados.
3. Listar las pantallas necesarias como `screens` (IDs reservados; se especifican en `ui-spec-writer`).
4. Críticar contra UXR, AC y accesibilidad.
5. Actualizar `index.md`/`changelog.md`; detenerse ante ambigüedad.

## Quality gates
Lineage `US → UXR → FLW` resoluble; `screens` presente; ninguna pregunta crítica oculta.

## Failure / blocking behavior
`BLOCKED` ante falta de requisitos o conflicto entre UXR; se registra y se pide decisión humana.

## Downstream consumers
`ui-spec-writer`, `claude-design-orchestrator`, `stitch-ui-generator` (precondición FLW), `ux-development-handoff`.

## Must NOT
- DO NOT INVENT MISSING INFORMATION. DO NOT BYPASS FLW/SCR TRACEABILITY.
- PRESERVE IDS AND PROVENANCE. HUMAN DECISIONS MUST REMAIN EXPLICIT.
- No definir diseño visual ni referenciar herramientas externas.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill genera especificaciones UX que dependen de línea base de requirements-engineering. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Definition of Done
FLW con requisitos y `screens`, listo para revisión humana y para que `ui-spec-writer` especifique cada SCR.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
