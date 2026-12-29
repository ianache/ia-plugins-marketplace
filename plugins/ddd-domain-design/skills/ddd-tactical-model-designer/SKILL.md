---
name: ddd-tactical-model-designer
description: Diseñar modelo táctico DDD a partir de DSP/SSP, contexto gobernado y outputs DDD previos, con trazabilidad y revisión humana.
metadata:
  version: "0.5.0"
---
# ddd-tactical-model-designer

## Objetivo
Diseñar modelo táctico DDD. Aggregates y raíces, entities, value objects, invariantes, servicios y transacciones.

## Contrato de entrada
Recibir `task-id`, `run-id`, `scope.yaml`, `plan.yaml`, referencias versionadas y los outputs aprobados de predecesores según DAG. Si faltan insumos críticos: BLOCKED.

## Procedimiento
1. Verificar entradas y fuentes con provenance.
2. Identificar hechos, inferencias, contradicciones y decisiones pendientes.
3. Elaborar diseño con alternativas y trade-offs, sin exceder alcance.
4. Revisar coherencia con bounded contexts, ubiquitous language, invariantes y contratos.
5. Guardar salida tipada `tactical-model.md` (type `CTLG`) en la ruta resuelta por `assets/pathmap.json` y reporte en `.iap_kbm/ddd-domain-design/runs/<run-id>/tasks/<task-id>/result.yaml`.

## Contrato de salida
Documento OKF `tactical-model.md` con `type: CTLG` e `indexes: AGG`, `id` estable, evidencias y trazabilidad; `result.yaml` de la tarea con `task_id`, `skill`, `status`, `inputs`, `outputs`, `evidence`, `findings`, `questions`, `started_at`, `finished_at`. Estados: DONE, BLOCKED, FAILED. DONE no significa aprobado.

## Gate
Requiere revisión humana cuando haya cambio de límite, contrato o regla; no autoaprobar.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill diseña dominios y agregados que dependen de línea base de solution-ideation (SSP/DSP). Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Reglas obligatorias
- Leer únicamente fuentes disponibles y declarar archivos ausentes; no inventar contenido de DSP, SSP, RCP, ADR, User Stories ni KB.
- El DSP gobierna alcance; SSP organiza trabajo y no lo amplía. Distinguir hipótesis de decisiones aprobadas.
- Preservar IDs y trazabilidad fuente→afirmación→decisión→artefacto; indicar procedencia, versión y skill productor en frontmatter compatible con OKF v0.2 según perfil corporativo disponible. No declarar conformidad si no se cuenta con dicho perfil.
- No editar artefactos de otros skills ni aprobar gates; emitir hallazgos y solicitud de revisión humana.
- No asumir que bounded context = microservicio, aggregate = tabla, domain event = evento de integración.
- Registrar ejecución con estado y evidencias en el plan gestionado por orchestrator.


## Norma corporativa objetivo — STD-OKF-001 v0.4.0-stable
- Antes de producir Markdown conceptual, leer `standards/STD-OKF-001-v0.4.0-stable.md` (ruta relativa a la raíz del plugin). Si no está disponible, bloquear publicación.
- Distinguir tres niveles: OKF mínimo, perfil COMSATEL y publicación. Ejecutar `python scripts/okf_validate.py <archivo> --level profile` antes de revisión y `--level publish --run <directorio-run>` antes de publicación.
- Los documentos conceptuales deben usar exclusivamente los campos corporativos `type`, `id`, `title`, `description`, `version`, `status`, `owner`, `classification`, `tags`, `generated.by`, `generated.at`, `sources`, y condicionalmente `product`, `bounded_context_id`, `pack`, `skill`, `related`. No crear aliases `artifact_type`, `source_refs`, `reviewed_by`, `lifecycle_status`.
- Usar `type: BC` para Bounded Context, `type: CTX` para Context Map y los tipos aprobados `AGG`, `VO`, `EVT` para especificaciones separadas. No crear otros tipos nuevos (incluido SSP) sin control de cambios. Documentos operativos YAML del orchestrator no son OKF.
- `stable` lo asigna únicamente la aprobación humana del gate (nunca la skill, que deja `draft`); nunca fabricar `verified`, `sources`, aprobaciones ni fechas históricas. `index.md` y `log.md` tienen tratamiento reservado.
- `related` requiere enlaces Markdown correspondientes en el cuerpo; preservar metadatos desconocidos al consumir documentos de terceros.

## Artefactos DDD v1.1.0
Generar especificaciones AGG/VO/EVT independientes cuando corresponda, con `bounded_context_id`, `pack`, `skill`, fuentes y relaciones BC/CTX. Validar cada artefacto con `scripts/okf_validate.py` antes de marcar la tarea como completada.

## Destino obligatorio v0.4.2
- Publicar todos los resultados propios del skill en `<workspace>/architecture/<ruta-por-tipo>/`, organizados por `run-id` para evitar colisiones: `architecture/<ruta-por-tipo>/`. El reporte operativo de tarea se conserva en `.iap_kbm/ddd-domain-design/runs/<run-id>/tasks/<task-id>/`.
- No escribir resultados conceptuales en `.iap_kbm/ddd-domain-design/runs/<run-id>/artifacts/`; registrar en el ledger las rutas efectivas.

## Contrato obligatorio de rutas (pathmap v1.0.0)
- Leer `assets/pathmap.md` y utilizar `assets/pathmap.json` como mapa ejecutable. La raíz de las rutas es el **workspace**.
- Los seis skills especializados deben escribir cada documento en la subcarpeta `./architecture/` correspondiente a su `type` OKF. No usar `design/ddd/` ni carpetas por run para documentos de KB.
- El orchestrator es el único responsable de los archivos operativos en `.iap_kbm/ddd-domain-design/runs/<run-id>/`.
- El orchestrator resuelve y entrega a cada skill `workspace_root`, `run_id`, `document_type`, `output_path`, `pathmap_version`, `gate`; el skill devuelve `actual_output_path` y evidencia.
- Validar con `scripts/validate_pathmap.py verify --workspace <workspace> --kind <type-o-archivo> --file <ruta>` antes de declarar un output completo. Bloquear tipos no mapeados, rutas incorrectas y archivos inexistentes.
- Solo aceptar rutas alternativas por instrucción explícita del usuario, registrando excepción y evidencia en el plan.
- Los Markdown conceptuales deben cumplir `STD-OKF-001-v0.4.0-stable.md` antes de gate y publicación.

## Plantilla de salida (v2.2.0)
- Las plantillas de este skill están en su propia carpeta: `skills/ddd-tactical-model-designer/templates/` (en las rutas de abajo, `templates/` es esa carpeta).
- Usar `templates/ctlg-agg-okf.md` para el catálogo `tactical-model.md`: OKF `type: CTLG` con `indexes: AGG` (tipo asignado por `assets/pathmap.json`, `typed_outputs`). El catálogo solo indexa los AGG (ID, aggregate, bounded context, ruta, entidades y VO, una fila por documento) y no repite sus definiciones; cada fila debe tener su documento `AGG`.
- Usar `templates/agg-okf.md` para cada Aggregate (`type: AGG`, con `bounded_context_id`) y `templates/vo-okf.md` para cada Value Object (`type: VO`). Las entidades se describen dentro del documento AGG de su agregado.
- Validar el catálogo con `scripts/validate_pathmap.py verify --kind tactical-model.md`, cada AGG con `--kind AGG` y cada VO con `--kind VO`, y todos con `scripts/okf_validate.py --level profile`, antes de pasar la tarea a revisión (`review`).


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
