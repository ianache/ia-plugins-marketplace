---
name: mobile-api-offline-integration-designer
description: Usar cuando se requiera diseñar integración api/bff, cache, almacenamiento local, sincronización y resiliencia offline en DTC-105 Mobile Flutter, bajo control del orchestrator y gates humanos.
metadata:
  version: "0.3.0"
---
# mobile-api-offline-integration-designer

## Propósito y límites
Diseñar integración API/BFF, cache, almacenamiento local, sincronización y resiliencia offline. Diseñar, no implementar código productivo ni alterar UX/UI aprobado. Usar fuentes autorizadas; declarar ausencias, versiones y supuestos.

## Recursos propios obligatorios
- `references/contract.md`: entradas/salidas, precondiciones y dependencias.
- `references/gate-checklist.md`: criterios del gate G4.
- `references/technical-guidance.md`: decisiones técnicas y anti-patterns.
- `templates/deliverable.md`: plantilla conceptual OKF v0.2 con tipo sujeto al catálogo.
- `templates/gate-evidence.json`: evidencia estructurada de evaluación.
- `scripts/validate.py`: validación estructural del entregable (no valida contenido semántico).
- `examples/README.md`: escenario sintético y trazabilidad.
- `assets/README.md`: convenciones de diagramas y anexos.

## Entradas
OpenAPI/AsyncAPI, FDT, ADR, políticas de seguridad, modelo de datos y tenancy. Antes de producir, verificar evidencia, fecha, versión y autorización de uso. Si falta una fuente crítica, emitir bloqueo.

## Salidas
integration/mobile-api-contracts.md; integration/offline-sync-design.md; integration/local-storage-design.md; integration/security-and-observability.md.
Todos los entregables de ingeniería van en design/mobile/<run-id>/ respetando las rutas relativas indicadas.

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
Este skill diseña experiencias móviles que dependen de línea base de architecture-design y UX. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Gate
G4: políticas de cache/TTL, conflicto y reintentos; secretos no embebidos; PKCE y tokens; telemetría sin PII. Solo el responsable humano designado puede autorizarlo; el orchestrator registra la decisión.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
