---
name: af-evidence-context-designer
description: Consolidar fuentes y construir Requirement Context Pack con evidencia trazable. Usar para RCP; evidence-register; source-inventory.
metadata:
  version: "0.4.0"
---

# af-evidence-context-designer

## Activación
Usar cuando consolidar fuentes y construir requirement context pack con evidencia trazable. Puede ejecutarse individualmente con sus precondiciones o por `af-requirements-orchestrator`.

## Entradas obligatorias
fuentes autorizadas, objetivo, alcance y, si existe, la línea base de negocio aprobada (G2). Si la iniciativa viene de `solution-ideation`, su handoff (`SOL` de etapa `handoff` y `handoff.json`) es una fuente más: este skill construye su propio RCP y no hereda requisitos de la ideación. La línea base de negocio (`business/`: BR, IMD, TRM, BCP y BO) la produce el plugin `business-knowledge`: citarla por ID en `related` y `sources`, sin redefinirla. Revisar `references/contract.md`; no suponer que una salida anterior está aprobada.

## Procedimiento
1. Delimitar producto, iniciativa, alcance y consumidor del resultado.
2. Inspeccionar fuentes autorizadas y versionadas; registrar provenance y clasificación de cada afirmación.
3. Consultar `references/technical-guidance.md`.
4. Elaborar artefactos conforme a `references/okf-v1.3-profile.md` y `templates/deliverable.md`; preservar los templates originales de cada capacidad.
5. Verificar completitud, contradicciones, IDs, fuentes, preguntas, owners y trazabilidad.
6. Ejecutar `scripts/validate.py` sobre el documento, emitir evidencia y solicitar aprobación humana G1.

## Salidas
RCP en `requirements/context-packs/` (borrador publicable). Devuelve `evidence-register` y `source-inventory` como JSON al orchestrator; solo este los persiste y conserva evidencias/gates bajo `.iap_kbm/requirements-engineering/runs/<run-id>/`.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill genera requisitos que dependen de línea base de business-knowledge. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Gate G1
Estado `READY`, `CONDITIONAL` o `NOT_READY` **no equivale a aprobación**. Una persona autorizada aprueba el gate; sin aprobación no habilitar tareas dependientes. Consultar `references/gate-checklist.md`.

## Restricciones
- No inventar actores, reglas, dependencias, prioridades, comportamientos ni criterios de aceptación.
- Diferenciar hechos, inferencias, supuestos, hipótesis, vacíos y decisiones humanas.
- Una User Story por archivo. El ID es `RCP-NNN-US-NNN` y es globalmente único (ver `af-user-story-designer`); un ID previo (`HU-NN-NN`, `US-001`) va en `legacy_id`, no en `id`. Reutilizar preguntas y EVD existentes.
- Markdown OKF v0.2 con STD-OKF-001 vigente; no asignar `verified` y dejar `status: draft`; `stable` lo asigna únicamente la aprobación humana del gate (`approve-gate`, actor `human:`), nunca la skill.
- No crear commits, MR ni publicar KB sin autorización explícita.
- Si el input requerido no existe, registrar bloqueo y pregunta; no fabricar evidencia.

## Contrato de conformidad documental
- Antes de entregar Markdown conceptual, ejecutar `python scripts/validate_okf.py <archivo.md>` desde la raíz del plugin (o el wrapper local `scripts/validate.py`).
- El resultado de validación no equivale a aprobación humana ni a publicación. En `--publication`, rechazar tipos no aprobados y metadatos inválidos.
- Aplicar STD-OKF-001 v0.4.0-stable como perfil objetivo; usar el catálogo aprobado de la versión vigente.
- Para outputs operativos JSON/YAML en `.iap_kbm/`, usar contratos operativos; no forzar frontmatter OKF.

## Mapeo obligatorio de rutas (v1.5.0)
Leer `../../assets/pathmap.md` desde el directorio del skill (o `assets/pathmap.md` desde la raíz del plugin). Antes de producir archivos, recibir del orchestrator `workspace_root`, `document_type`, `output_dir`, `pathmap_version`, `run_id` y `override`. Verificar `type` del frontmatter contra el contrato y guardar en el destino resuelto. Reportar rutas reales en el manifiesto de salida; detenerse ante tipo desconocido, ruta divergente o falta de contrato. Nunca escribir documentos especializados en `.iap_kbm/`. Ejecutar validación OKF v0.4.0-stable.
