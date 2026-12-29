---
name: microservice-reconstruction-analyzer
description: Reconstrucción As-Is para microservicios Greenfield, Brownfield o Evolution con trazabilidad a KB y ADR.
metadata:
  version: "0.4.0"
---
# Reconstrucción As-Is

## Responsabilidad
Inspeccionar repositorio, rutas reales, OpenAPI, código Spring Boot, dependencias, persistencia, eventos, tests y configuración; citar archivo y commit por afirmación. No inferir runtime a partir de código sin evidencia.

## Entradas
`scope.yaml`, artefactos DDD `BC/CTX/AGG/VO/EVT`, ADR, DSP/SSP si aplica, KB `codebase/<MICROSERVICIO>`, y repositorios/commits cuando existan. No inventar fuentes ausentes.

## Salida
`design/microservices/<servicio>/as-is/architecture-reconstruction.md`; si es Markdown conceptual, frontmatter y provenance STD-OKF-001 v0.4.0-stable; YAML operativo sin frontmatter OKF. Mantener `sources` y enlaces a evidencias, y declarar incertidumbre.

## Contrato y gate
La tarea del orchestrator especifica inputs, outputs, acceptance y gate de entrada. Entregar evidencia verificable y revisión antes de DONE. No hacer push ni Merge Request sin autorización explícita.


## Output Pathmap obligatorio
- Leer el contrato de ejecución recibido del orchestrator. No elegir el directorio por cuenta propia.
- Usar `assets/pathmap.md` y `assets/pathmap.json` (raíz del plugin); validar con `scripts/validate_pathmap.py`.
- Escribir entregables especializados en la ruta asignada por el pathmap (`design/` o `codebase/<servicio>/`); reportar `document_type`, `output_path`, `pathmap_version` y evidencia de validación.
- Una ruta diferente solo procede por instrucción explícita del usuario y debe quedar registrada en el ledger.
- El orchestrator mantiene planes, gates y ledger bajo `.iap_kbm/microservice-api-design/runs/<run-id>/`.
- Los Markdown generados requieren frontmatter conforme a `STD-OKF-001 v0.4.0-stable`, sin inventar tipos documentales aprobados.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"


## CA-04.3

**Protocolo Epistémico (CA-04.3):**

Si alguna entrada obligatoria (documento OKF requerido) está en `draft` o no es `stable`:
- Marcar documento de salida con `x-condition: waived-upstream`
- NO promocionar a `stable` hasta que la entrada sea `stable`
- Registrar en `ledger.yaml` la decisión y justificación
