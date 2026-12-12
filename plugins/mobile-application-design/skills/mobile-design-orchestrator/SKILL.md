---
name: mobile-design-orchestrator
description: Usar cuando se requiera planificar, delegar, supervisar gates y encadenar skills de dtc-105 sin aprobarse a sí mismo en DTC-105 Mobile Flutter, bajo control del orchestrator y gates humanos.
metadata:
  version: "0.3.0"
---
# mobile-design-orchestrator

## Propósito y límites
Planificar, delegar, supervisar gates y encadenar skills de DTC-105 sin aprobarse a sí mismo. Diseñar, no implementar código productivo ni alterar UX/UI aprobado. Usar fuentes autorizadas; declarar ausencias, versiones y supuestos.

## Recursos propios obligatorios
- `references/contract.md`: entradas/salidas, precondiciones y dependencias.
- `references/gate-checklist.md`: criterios del gate G0-G6.
- `references/technical-guidance.md`: decisiones técnicas y anti-patterns.
- `templates/deliverable.md`: plantilla conceptual OKF v0.2 con tipo sujeto al catálogo.
- `templates/gate-evidence.json`: evidencia estructurada de evaluación.
- `scripts/validate.py`: validación estructural del entregable (no valida contenido semántico).
- `examples/README.md`: escenario sintético y trazabilidad.
- `assets/README.md`: convenciones de diagramas y anexos.

## Entradas
solicitud, escenario, alcance, fuentes y actores de aprobación. Antes de producir, verificar evidencia, fecha, versión y autorización de uso. Si falta una fuente crítica, emitir bloqueo.

## Salidas
.iap_kbm/mobile-application-design/runs/<run-id>/state.json; .iap_kbm/mobile-application-design/runs/<run-id>/execution-plan.json; .iap_kbm/mobile-application-design/runs/<run-id>/gate-register.json.
Los outputs operativos son exclusivamente comsatel/ y no son documentos OKF.

## Procedimiento de ejecución
1. Leer `references/contract.md`, `references/technical-guidance.md` y las fuentes verificables.
2. Validar precondiciones del gate anterior y escenario (Greenfield, Brownfield, Evolution).
3. Diseñar con referencias a BC/CTX, ADR, US, UXR/FLW/SCR, CMP/TKN, OpenAPI/FDT y commits según aplique.
4. Producir entregables con provenance, decisiones y alternativas; ejecutar `scripts/validate.py` para cada Markdown.
5. Evaluar `references/gate-checklist.md`; preparar evidencia en `templates/gate-evidence.json` sin autoaprobar.
6. Reportar rutas, riesgos, brechas y gate solicitado al orchestrator.

## Reglas de gobierno
- `.iap_kbm/mobile-application-design/runs/<run-id>/`: plan, estado, evidencias, aprobaciones y bloqueos.
- `design/mobile/<run-id>/`: entregables técnicos OKF v0.2; STD-OKF-001 v0.4.0-stable si está disponible en el workspace.
- Usar `type: MOB` (Mobile Application Technical Design), aprobado en STD-OKF-001 v0.4.0-stable.
- No generar ni modificar prototipos Stitch/Figma/Claude Design, pantallas visuales, Atomic Design o Design Tokens.
- No equiparar automáticamente features Mobile con MicroUIs, Bounded Contexts, microservicios o APIs.
- No inventar aprobación humana, resultados de tests, acceso a repositorios, publicación ni cumplimiento de stores.
- No almacenar tokens, credenciales o PII en los artefactos.

## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere línea base upstream (p.ej., architecture-design o web-platform-design) sin `status: stable`, propagar `x-condition: waived-upstream` a todos los documentos OKF generados (arquitectura móvil, especificaciones de UI, contratos de API) y bloquear su promoción a `stable` hasta que se cierren las brechas. Registrar en `ledger.yaml` la decisión y justificación.

## Gate
G0-G6: secuenciación condicionada, evidencia de outputs, gates humanos, bloqueo por dependencias y reporte final. Solo el responsable humano designado puede autorizarlo; el orchestrator registra la decisión.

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
