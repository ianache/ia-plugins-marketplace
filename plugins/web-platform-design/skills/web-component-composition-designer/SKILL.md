---
name: web-component-composition-designer
description: Usar para mapear ux/ui a componentes técnicos sin rediseñar ux en el diseño técnico de plataformas Web Angular Shell y MicroUIs; produce artefactos trazables bajo design/web y no altera UX/UI.
metadata:
  version: "0.3.0"
---
# web-component-composition-designer

## Recursos del skill
- `references/contract.md`: contrato versionado, dependencias y criterios de aceptación.
- `references/gate-checklist.md`: checklist de revisión humana.
- `templates/deliverable.md`: plantilla OKF orientativa (tipo sujeto a catálogo aprobado).
- `scripts/validate.py`: verificador estructural local, no reemplaza aprobación.
- `examples/README.md`: ejemplo de invocación y evidencias.
- `assets/README.md`: convenciones para diagramas y recursos del skill.

## Propósito
Mapear UX/UI a componentes técnicos sin rediseñar UX. Separar diseño técnico Web del diseño UX/UI, que pertenece a otro plugin.

## Entradas requeridas
SCR, CMP, TKN, UX/UI handoff, rutas, Design System, arquitectura Shell/MicroUIs. Validar existencia y versiones; si falta una fuente crítica, registrar bloqueo, nunca inventar evidencias.

## Salidas obligatorias
composition/component-mapping.md; composition/routing-navigation.md; composition/state-management.md; composition/interaction-states.md.

Escribir **solo** dentro de `design/web/<run-id>/`, manteniendo subcarpetas indicadas. Cada Markdown conceptual debe cumplir STD-OKF-001 v0.4.0-stable (Google OKF v0.2), con `type`, `id`, `version`, `status`, `generated`, `sources`, `pack`, `skill` y enlaces trazables. Si el tipo no está registrado, solicitar aprobación para ampliarlo; no etiquetar falsamente como API/FDT/ADR.

## Procedimiento
1. Leer el manifiesto de alcance y la evidencia disponible, y distinguir hechos de supuestos.
2. Producir los artefactos con referencias explícitas a US, UXR, FLW, SCR, CMP, TKN, BC, OpenAPI, FDT y ADR cuando correspondan.
3. Validar consistencia de arquitectura, seguridad, tenancy, performance, accesibilidad implementable, observabilidad y contratos aplicables.
4. Emitir evidencia y asuntos abiertos; entregar al orchestrator para gate **G3**. No autoaprobar gates ni publicar a KB.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill diseña plataforma web que depende de línea base de architecture-design. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Restricciones
- No crear ni modificar wireframes, prototipos, componentes visuales ni Design Tokens; consumir el handoff UX/UI aprobado.
- No inferir un MicroUI por cada pantalla ni un Bounded Context por cada MicroUI.
- No colocar reglas de dominio en Shell ni en BFF; las adaptaciones BFF deben justificarse.
- No inventar validaciones de Figma, GitLab, repositorio ni identidad humana.

## Contrato de límites MicroUI
Consultar Bounded Contexts y Context Map del DDD Pack, APIs/OpenAPI/FDT y flujos UX/UI para identificar dependencias. No imponer correspondencia 1:1 entre MicroUI, BC, API, microservicio o pantalla. Registrar mapping, ownership, cohesión de UX, autonomía de despliegue, integración cross-context y decisiones de partición; escalar excepciones al gate de arquitectura G2.

## Cuándo activar este skill
Activa este skill cuando el orchestrator lo seleccione para su tarea especializada y las dependencias estén aprobadas. No ejecutar cambios en repositorios ni publicar sin autorización humana.

## Contrato de ejecución Claude Code
- Lee las fuentes autorizadas desde el workspace y cita sus rutas, commit o versión. No inventes evidencias ni decisiones aprobadas.
- Produce los artefactos de ingeniería en `design/web/<run-id>/` y no escribas allí estado de ejecución.
- Conserva planes, registro de gates, decisiones operativas y trazas en `.iap_kbm/web-platform-design/runs/<run-id>/`.
- Si faltan contratos de UX/UI, DDD, OpenAPI o FDT requeridos, registra la brecha y solicita resolución; no reconstruyas UX/UI desde suposiciones.
- Los Markdown conceptuales deben ajustarse a Google OKF v0.2 y STD-OKF-001 v0.4.0-stable; usar solo tipos registrados en el estándar (`WEB` está aprobado en v0.4.0-stable).
- Devuelve un resumen con archivos generados, fuentes utilizadas, riesgos, bloqueos y gate solicitado.

## Recursos obligatorios del skill (Claude Code)
- `references/technical-guidance.md`: método especializado y criterios técnicos.
- `templates/deliverable-specific.md`: estructura de salida especializada; `type: WEB` (aprobado en STD-OKF-001 v0.4.0-stable).
- `templates/gate-evidence.json`: contrato de evidencia, pendiente de aprobación humana.
- `examples/sample-input.json` y `examples/sample-output.json`: contratos de ejemplo, no evidencia real.
- `assets/diagram-conventions.md`: convenciones de diagramas editables.
- `scripts/validate_resources.py`: verificación de integridad de recursos.
Leer los recursos especializados antes de generar entregables; no limitarse al `SKILL.md`.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
