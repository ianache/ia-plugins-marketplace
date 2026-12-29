---
name: dm-data-boundary-designer
description: Establecer ownership de datos por BC y servicio, esquema, multitenancy, integración entre contextos y excepciones ADR.
metadata:
  version: "0.4.0"
---
# dm-data-boundary-designer

## Objetivo
Establecer ownership de datos por BC y servicio, esquema, multitenancy, integración entre contextos y excepciones ADR.

## Entradas y precondiciones
- `scope.yaml`, ADR aplicables, fuentes reales con ruta/commit y permisos.
- Context Pack de requerimientos, modelo conceptual AF y artefactos DDD (`BC`, `CTX`, `AGG`, `VO`, `EVT`) cuando correspondan.
- FDT, contratos OpenAPI, inventario de servicios y esquemas, si existen.
- Si falta una fuente crítica, registrar bloqueo; nunca inventar esquemas, reglas o evidencia.

## Proceso
1. Leer `plan.yaml`, `ledger.yaml` y `gates.yaml` del run; verificar dependencias y gate de entrada.
2. Inspeccionar fuentes, distinguir hechos observados de hipótesis y decisiones To-Be.
3. Producir el resultado con referencias a IDs y fuentes, siguiendo ADR y estándares.
4. Ejecutar `python scripts/validate.py <documento>.md` (delegado en `scripts/validate_okf.py`) y `scripts/validate_pathmap.py --run-id <run-id> --file <ruta> --type LDM`; registrar evidencia de salida para que el orchestrator cierre la tarea.

## Salida
- `design/database/<run-id>/to-be/logical-data-model.md` (`type: LDM`). Entregar la primera versión del LDM con su sección de límites y ownership; `dm-logical-model-designer` completa y versiona ese mismo documento en T02. Usar `templates/ldm-okf.md`, asignar `skill: dm-data-boundary-designer` y conservar el mismo `id` en la actualización posterior.
- Referencias trazables, riesgos, incertidumbres, preguntas y propuesta de gate.

## Reglas
- Documentos OKF (`STD-OKF-001 v0.4.0-stable`): metadatos obligatorios, SemVer, `generated.by`, `generated.at`, `sources`, `pack`, `skill`, `bounded_context_id` y `schema_id` cuando apliquen.
- No publicar ni modificar repositorios sin aprobación humana; no asumir BC=esquema ni AGG=tabla.
- La ubicación final de migraciones depende de ADR y convenciones verificadas de la codebase.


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
