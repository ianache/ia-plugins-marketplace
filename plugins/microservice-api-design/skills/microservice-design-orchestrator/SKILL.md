---
name: microservice-design-orchestrator
description: Planifica, coordina y controla los seis skills de diseño de microservicios, sus contratos, dependencias, gates y handoff; preserva trazabilidad DDD→API→código.
metadata:
  version: "0.5.0"
---

# Microservice Design Orchestrator

## Activación
Usar ante iniciativas de microservicios Greenfield, Brownfield o Evolution. No reemplaza a los skills especializados.

## Responsabilidad
1. Identificar escenario (`greenfield`, `brownfield`, `evolution`), alcance, fuentes, repositorio y ADR.
2. Crear `.iap_kbm/microservice-api-design/runs/<run-id>/` con plan, estado y register de gates.
3. Seleccionar pasos según escenario y entregables solicitados, sin omitir precondiciones.
4. Encargar trabajo al skill correspondiente; validar outputs contra `assets/pathmap.md`.
5. Detener dependientes cuando gate previo esté pendiente o bloqueado. No aprobar gates.
6. Consolidar trazabilidad DDD→servicio→API/evento→KB→código→tests y preparar handoff para aprobación y publicación gobernada.

## Flujo base
G0 fuentes/alcance/ADR → G1 As-Is (Brownfield/Evolution) + diseño de límites → G2 arquitectura/contratos API/eventos → G3 diseño de funcionalidades (FDT) → G4 impacto/compatibilidad → G5 handoff y verificación.

(Los tres escenarios comparten el mismo DAG; la búsqueda de As-Is en Brownfield/Evolution depende de estas instrucciones y de la revisión humana, sin tarea de replicación de código. La evidencia de `review`, `complete` y `approve-gate` debe ser un archivo existente dentro del workspace.)


## Control del run
Usar `python scripts/workflow.py init --workspace . --run-id <run-id> --scope <scope-id> --scenario greenfield|brownfield|evolution --service <microservicio>`. Los tres escenarios requieren `codebase/<microservicio>` (o `--codebase-service` si difiere); `init` valida antes de crear el run y un fallo no deja carpeta. Editar plan y validar DAG con `check`; obtener aprobación humana G0. Ningún skill puede aprobar su propio gate.

Ciclo por tarea: `start` → `review --evidence` → `complete --evidence`; los registros del run son YAML (STD-RUN-001) y los runs JSON anteriores se convierten con `migrate-run`. El gate de entrada de cada tarea es el gate previo; el de cierre es el propio. `check` rechaza ciclos de gates. Cada gate se aprueba con `approve-gate --actor human:<nombre> --evidence <ref>`; los scripts no autentican identidad.

## Enrutamiento obligatorio por pathmap (v1.5.0)
Al iniciar G0, leer `assets/pathmap.md` y registrar versión en `.iap_kbm/microservice-api-design/runs/<run-id>/`. Para cada tarea, identificar `document_type` OKF, resolver `output_dir`, emitir contrato individual (`workspace_root`, `run_id`, `skill`, `document_type`, `output_dir`, `pathmap_version`, `override`, `gate`, `inputs`, `required_standard`) y entregarlo al skill especializado.

**Rutas:**
- Operativo: `.iap_kbm/microservice-api-design/runs/<run-id>/`
- Entregables diseño: `design/microservices/<microservicio>/` (cuelga directamente de workspace_root)
- OpenAPI: `codebase/<microservicio>/` (según `assets/pathmap.json`)
- Nunca: `.iap_kbm/microservice-api-design/workspaces/` ni otras subcarpetas de control como `workspace_root`

Comprobar con `scripts/validate_pathmap.py` los manifiestos reales y el frontmatter antes de aprobar la salida técnica de G1–G5. Bloquear tipos desconocidos, divergencias y cambios no autorizados. Solo una instrucción explícita del usuario habilita una excepción registrada.

## Funcionalidades y FDT
Ejecutar `microservice-functionality-designer` después de contratos API/eventos (G2) y antes de impacto/handoff (G3). Producir `functionalities/fdt-manifest.yaml` y una FDT por capacidad dentro del alcance. `FUNCTIONALITY_DESIGN_READY` se materializa como control obligatorio al cerrar la tarea FDT; sin FDT válidas no se permite DONE. Verificar referencias de QA/Data y no fabricar evidencias.

Publicar FDT aprobadas mediante MR en KB `codebase/<MICROSERVICIO>/docs/functionalities/`. El coding agent consume FDT + OpenAPI + ADR y escribe código en rutas verificadas.

## Contrato de conformidad documental
- Antes de entregar Markdown conceptual, ejecutar `python scripts/validate_okf.py <archivo.md>` desde la raíz del plugin.
- El resultado de validación no equivale a aprobación humana ni a publicación. En `--publication`, rechazar tipos no aprobados y metadatos inválidos.
- Aplicar STD-OKF-001 v0.4.0-stable como perfil objetivo.
- Mantener trazabilidad DDD→servicio→API/evento→KB→código→tests y registrar discrepancias sin sobrescrituras silenciosas.
- Para outputs operativos JSON/YAML en `.iap_kbm/`, usar contratos operativos; no forzar frontmatter OKF.

## Política de gates
READY, CONDITIONAL y NOT_READY son resultados técnicos; solo `approved: true` por humano autorizado habilita dependientes. No afirmar que un registro del run autentica identidad. No commit/merge/publicación automática.

## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere aprobación de `ddd-domain-design` (domain-design-pack.md `stable`) sin obtenerla, propagar `x-condition: waived-upstream` a todos los documentos OKF generados (APIs, contratos, eventos) y bloquear su promoción a `stable` hasta que se cierre esa brecha. Registrar en `ledger.yaml` la decisión y justificación.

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
