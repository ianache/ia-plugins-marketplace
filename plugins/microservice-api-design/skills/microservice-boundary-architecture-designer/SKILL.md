---
name: microservice-boundary-architecture-designer
description: Diseña límites de servicios y arquitectura hexagonal To-Be a partir de DDD, ADR y evidencia As-Is; sirve Greenfield y Evolution.
metadata:
  version: "0.3.0"
---
# Microservice Boundary & Architecture Designer

- Entradas: BC, CTX, AGG, VO, EVT, DSP/SSP, ADR, ASR, repositorios y As-Is cuando aplique.
- Para cada servicio: responsabilidades, ownership, inbound adapters, application services, dominio, outbound ports/adapters, dependencias, C4 y NFR. Un BC no equivale obligatoriamente a un microservicio.
- No redefinir el DDD aprobado. Reportar divergencias y decisiones pendientes.
- Salidas: `service-boundaries.md` y `service-architecture.md` en `design/microservices/<servicio>/`; además `c4-architecture.md` (tipo `C4`) en `codebase/<servicio>/docs/`.
- Aplicar STD-OKF-001 v0.4.0-stable; referenciar ADR y fuentes verificadas.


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
