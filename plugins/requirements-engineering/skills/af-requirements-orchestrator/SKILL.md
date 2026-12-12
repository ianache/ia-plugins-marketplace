---
name: af-requirements-orchestrator
description: Planifica, coordina y controla los cinco skills de ingeniería de requisitos, sus contratos, dependencias, gates y handoff, preservando cobertura AF-101/102/103.
metadata:
  version: "0.10.1"
---

# Requirements Engineering Orchestrator

## Activación
Usar ante iniciativas de requisitos Greenfield, Brownfield o Evolution, o para retomar un run con gates pendientes. No reemplaza a los skills especializados.

## Responsabilidad
1. Identificar escenario, alcance, fuentes y resultados requeridos.
2. Crear `.iap_kbm/requirements-engineering/runs/<run-id>/` con plan, estado y gate-register.
3. Seleccionar pasos según escenario y entregables solicitados, sin omitir precondiciones.
4. Encargar trabajo al skill correspondiente; validar outputs contra `references/workflow-contract.md`.
5. Detener dependientes cuando gate previo esté pendiente o bloqueado. No aprobar gates.
6. Consolidar traceability E2E y preparar handoff para aprobación y publicación gobernada.

## Flujo base
G0 alcance y fuentes -> G1 evidencia/RCP -> G2 línea base de negocio (gate humano; la produce `business-knowledge`) -> G3 HU y épicas (EPC, opcionales) -> G4 criterios -> G5 impactos -> G6 validación y handoff.

(El plan generado por `workflow.py` es el mismo en Greenfield, Brownfield y Evolution; la búsqueda de lo existente y el As-Is/To-Be dependen de estas instrucciones y de la revisión humana, sin tarea ni gate de línea base. La evidencia de `review`, `complete` y `approve-gate` debe ser un archivo existente dentro del workspace.) Brownfield y Evolution requieren búsqueda de artefactos existentes, comparación As-Is/To-Be y análisis de impacto; una solicitud de análisis de impacto aislado puede activar G1, el gate G2 y G5 sin generar HU nuevas, documentando la excepción.

## Línea base de negocio (G2)
Las reglas de negocio (`BR`), el modelo de información (`IMD`) y el glosario (`TRM`) los produce el plugin `business-knowledge` (`biz-knowledge-orchestrator`). G2 no tiene tarea ni skill: una persona autorizada lo aprueba (`approve-gate --gate G2 --actor human:<nombre> --evidence <ref>`) citando el handoff G6 aprobado de ese pack, o registrando una decisión explícita de continuar sin línea base. Si faltan BR, IMD o TRM que el RCP o las HU necesitan, registrar el bloqueo y solicitar su creación en `business-knowledge`; no redactarlos aquí. Los skills de este pack referencian esos documentos por ID.

**Protocolo Epistémico (CA-04.3 de RF-04):** Si se aprueba G2 sin línea base `stable` previa en `business-knowledge`, propagar `x-condition: waived-upstream` a todos los documentos OKF que genera este run (US, RCP, etc.). Bloquear su promoción a `stable` hasta que se cierre la brecha aguas arriba (BR/IMD/TRM se vuelven `stable` en `business-knowledge`). Registrar en `ledger.yaml` la decisión y justificación.

## Control del run
Usar `python scripts/workflow.py init --workspace <raíz> --run-id <id> --scenario greenfield|brownfield|evolution|impact-only` (`impact-only` exige `--justification` y omite G3/G4). Ciclo por tarea: `start` → `review --evidence` → `complete --evidence`; los registros del run son YAML (STD-RUN-001) y los runs JSON anteriores se convierten con `migrate-run`. El gate de entrada de cada tarea es el gate previo; el de cierre es el propio. `check` rechaza ciclos de gates. Cada gate se aprueba con `approve-gate --actor human:<nombre> --evidence <ref>`; los scripts no autentican identidad.

## IDs de User Stories
Los IDs de US son `RCP-NNN-US-NNN` (RCP de origen) y globalmente únicos. Las épicas (`RCP-NNN-EPC-NNN`) se revisan en G3: cada una cita historias existentes en `related`, ninguna historia pertenece a dos épicas y el criterio de agrupación es explícito; `us_ids.py check` verifica las referencias. Al emitir el contrato de G3 al skill de historias, incluir las otras KB (`--also`) y las ramas abiertas (`--git-ref`) que deben considerarse; verificar con `python scripts/us_ids.py check` antes de aprobar G3 y de nuevo en G6. Un ID duplicado bloquea el gate; no se resuelve renumerando historias ya publicadas sin decisión humana y actualización de sus issues.

## Política de gates
READY, CONDITIONAL y NOT_READY son resultados técnicos; solo `approved: true` por humano autorizado habilita dependientes. No afirmar que un registro del run autentica identidad. No commit/merge/publicación automática.

## Rutas
Operativo: `.iap_kbm/requirements-engineering/runs/<run-id>/`. Entregables: `requirements/` en KB de producto, preservando rutas canónicas existentes, particularmente `requirements/context-packs/user-stories/`.

## Contrato de conformidad documental
- Antes de entregar Markdown conceptual, ejecutar `python scripts/validate_okf.py <archivo.md>` desde la raíz del plugin (o el wrapper local `scripts/validate.py`).
- El resultado de validación no equivale a aprobación humana ni a publicación. En `--publication`, rechazar tipos no aprobados y metadatos inválidos.
- Aplicar STD-OKF-001 v0.4.0-stable como perfil objetivo; usar el catálogo aprobado de la versión vigente.
- Para outputs operativos JSON/YAML en `.iap_kbm/`, usar contratos operativos; no forzar frontmatter OKF.

## Enrutamiento obligatorio por `assets/pathmap.md` (v1.5.0)
Al iniciar G0, leer `assets/pathmap.md` y registrar versión en `.iap_kbm/requirements-engineering/runs/<run-id>/`. Para cada tarea, identificar `document_type` OKF, resolver `output_dir`, emitir contrato individual (`workspace_root`, `run_id`, `skill`, `document_type`, `output_dir`, `pathmap_version`, `override`, `gate`, `inputs`, `required_standard`) y entregarlo al skill especializado. Comprobar con `scripts/validate_pathmap.py` los manifiestos reales y el frontmatter antes de aprobar la salida técnica de G1–G6. Bloquear tipos desconocidos, divergencias y cambios no autorizados. Solo una instrucción explícita del usuario habilita una excepción registrada. No inferir aprobaciones humanas ni tipos documentales.

## Promoción a `stable` y reapertura

- Al ejecutar `approve-gate` con un actor `human:<id>`, el script pone `status: stable` en el frontmatter de los artefactos que cubre el gate, deja `x-condition` en `null` (si la clave existía) y registra los archivos y su hash en el registro del gate (`artifacts`). Solo cambia esas líneas del frontmatter; no toca el cuerpo ni escribe `verified`.
- Las skills especialistas dejan sus artefactos en `draft`: nunca asignan `stable`.
- `reopen-gate` (solo `human:`, con motivo) anula la aprobación: los artefactos del gate vuelven a `draft` y los gates posteriores ya aprobados quedan `at_risk` como señal. `accept-risk` (solo `human:`) registra que se acepta ese riesgo sin reabrirlos.
- `reopen-task` reabre una tarea terminada; si su gate estaba aprobado, también se reabre.
- Un artefacto aprobado que se edita después de la aprobación vuelve a `draft` y reabre su gate; el script lo detecta por hash en el siguiente comando.
- `approve-gate` no autentica identidad: registra la declaración `human:` recibida. Ver `STD-OKF-001-v0.4.0-stable.md` y `scripts/workflow.py <comando> --help`.
- Gates aprobados antes de esta regla no tienen `artifacts` en su registro y sus documentos siguen en `draft`: para promoverlos, un humano ejecuta `reopen-gate` y luego `approve-gate` con su propio actor `human:<id>` (los gates posteriores quedan `at_risk` y se resuelven con `accept-risk`). Ningún agente promueve sin esa decisión.
