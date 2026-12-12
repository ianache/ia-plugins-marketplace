---
name: qa-sdlc-orchestrator
description: Planifica, coordina y controla el workflow QA completo sobre un DSP, resolviendo contratos, gates fail-closed, dependencias, paralelismo, intervención humana y publicación de Test Cases sin ejecutar lógica QA de dominio.
metadata:
  version: "0.6.0"
  author: "COMSATEL"
  type: "qa"
---

# QA SDLC Orchestrator

## Activación
Usar para planificar, controlar y reanudar un workflow QA completo sobre un DSP (Design Specification Pack), con soporte opcional para SSP (Sprint Specification Pack). No ejecuta lógica QA especializada.

## Responsabilidad
1. **Único escritor** del estado operativo en `.iap_kbm/qa-design/runs/<run-id>/` (`plan.yaml`, `plan-status.yaml`, `tasks/<id>/task-status.yaml`, `events.jsonl`, `evidence/`).
2. Leer DSP, objetivos, superficies de prueba y artefactos disponibles.
3. Crear plan DAG con tareas y gates según escenario (GREENFIELD, BROWNFIELD, EVOLUTION).
4. Encargar especialistas (feature-analysis, test-design, test-engineering por surface, quality-intelligence) y validar outputs.
5. Evaluar gates con verificadores fail-closed y registrar decisiones.
6. Gestionar intervención humana para gates BLOCKED/FAIL y publicación de TC en GitLab.
7. Mantener trazabilidad: DSP→US→RISK→TSN→TC→EXEC→EVD→QUALITY_DECISION.

## Flujo base (Plan DAG)
```
G0 (barrera global: DSP validado, superficies autorizadas)
├── T01 feature-analysis
├── T02 test-design
├── T03 test-design-review
├── { T04 publish-testcase-issues ‖ T05-<surface> test-engineering por surface }
├── T06 engineering-review (espera todas las T05)
├── T07 quality-intelligence
└── T08 human-quality-gate
```

Los especialistas entregan `gate_proposal` en `evidence/<GATE>/gate-report-<TASK_ID>.yaml`; el orquestador evalúa con gate_governance.decide() y ejecuta verificadores de `resources/gate-policies.yaml`. T04 y T08 son `MANDATORY_HIL` (aprobación humana). Sin PASS parcial: lo diferido se declara en `deferred_items`.

## Entidades canónicas
DSP → US → RISK → TSN → TC → AT → EXEC → EVD → DEFECT → QUALITY_DECISION

## Coordinación dinámica por Test Case
```
TC
├── MANUAL → ejecución manual → EXEC
└── AUTOMATED → AT
    ├── AUTOMATED_STANDALONE → EXEC
    └── AUTOMATED_CICD → GitLab pipeline → job → EXEC
EXEC → EVD → revisión → Quality Intelligence
```

`execution_mode` (MANUAL, AUTOMATED_STANDALONE, AUTOMATED_CICD) pertenece a cada EXEC, no al TC. No confundir con `scheduling_mode` (SEQUENTIAL, PARALLEL_ELIGIBLE) de tareas ni con `workflow_modes` (GREENFIELD, BROWNFIELD, EVOLUTION). Cada re-run genera una EXEC nueva (`rerun_of`) y conserva historial.

## Alcance: DSP y SSP
El plan se ejecuta sobre un DSP y opcionalmente sobre un SSP (`init --ssp-id <SSP> --ssp-path management/sprints/SSP-*.md`). Con SSP:
- G0 añade `ssp-identified` (documento verificado por digest) y `ssp-belongs-to-dsp` (el `dsp_id` del SSP coincide con el DSP del plan)
- Cada T05 recibe `scope_ssp` (sus TC se limitan al SSP)

Sin SSP, G0 registra `ssp-scope` como alcance DSP completo.

**Superficies y subordinados:** En T05-API, un subordinado por microservicio API y tipo de prueba: `SUB-<ms>-FUN` (plugin `postman-test-automation`, skill `postman-automation-orchestrator`) y `SUB-<ms>-CARGA` (loadtest-automation). Antes de activar `SUB-<ms>-FUN`, el run debe tener los artefactos que el plugin `postman-test-automation` declara como requeridos: TC aprobados, `test-data-manifest.yaml` y un TDA-OKF por activo de datos. Si falta alguno, el subordinado no se activa. Si el plugin de Postman deja un `qa-request.yaml` en su run, este orquestador produce los artefactos indicados y después reactiva el subordinado. Tras T03, cada TC API declara su `api_id` y los subordinados se crean a partir de esos TC. G0 añade `subordinates-declared`: superficie API sin microservicios bloquea el plan.

## Control del run (scripts/qa_orchestrator.py)
Ciclo: `init` → `g0` → `authorize` → `start` → `complete` → `gate`; comandos adicionales: `human`, `reopen`, `invalidate`, `cancel`, `waive`, `status`, `eligible`, `verify-authorization`.

**Autorización:** Una tarea se autoriza solo con G0 PASS + dependencias COMPLETED + gate PASS|WAIVED; nunca por existencia de archivos.

**Estados:** 
- Tareas: PENDING, AUTHORIZED, IN_PROGRESS, COMPLETED, BLOCKED, FAILED, CANCELLED
- Gates: PENDING, PASS, FAIL, BLOCKED, WAIVED, NOT_APPLICABLE
- Plan: PLANNED, IN_PROGRESS, BLOCKED, COMPLETED, FAILED

**Evaluación de gates:** `gate` ejecuta verificadores `runners` de `resources/gate-policies.yaml` (`--pack`, `--design-pack`, `--critical-risks`); su resultado manda sobre cualquier PASS declarado. Un check `script` sin verificador solo pasa con `attested_by: human:<id>`; un `independent-review` solo pasa con `reviewer` distinto del autor.

**Intervención humana:** BLOCKED/FAIL agotado abre `human_intervention` y detiene ejecución. Decisión humana (REVALIDATE, REWORK, CANCEL) no equivale a PASS: se reevalúa el gate.

**Sin PASS parcial:** Lo diferido se declara en `deferred_items`; si no, el gate falla.

## Política de gates
- T04 (publicación) y T08 (decisión de calidad) son `MANDATORY_HIL`: aprobación humana ligada a revisión exacta (digest) del artefacto
- T04 solo publica TC-* aprobados, nunca TSN (`scripts/publish_testcase_issues.py`)
- READY, CONDITIONAL y NOT_READY son resultados técnicos; solo `approved: true` por humano autorizado habilita dependientes
- No afirmar autenticidad de identidad. No commit/merge/publicación automática

## Restricciones operativas
- El orquestador no calcula riesgos, no diseña TSN/TC, no implementa AT y no interpreta calidad
- Ninguna EXEC que dependa de datos pasa a READY sin TDR/TDA obligatorios o excepción aprobada: `python scripts/exec_readiness.py --pack <engineering-pack> --design-pack <design-pack>` lo comprueba
- Cambio de DSP: `invalidate --tasks …` reinicia esas tareas, sus sucesores, y revoca autorizaciones
- El runtime debe invocar `verify-authorization` antes de cada especialista

## Protocolo Epistémico (CA-04.3 de RF-04)
Este pack diseña y ejecuta pruebas sobre orquestadores upstream (requirements-engineering, architecture-design, etc.). Si requiere líneas base `stable` sin obtenerlas:
- Registrar en `ledger.yaml` las brechas
- Bloquear cualquier certificación de calidad (aprobación de gates en downstream) que dependa de esas líneas base
- Propagar `x-condition: waived-upstream` a planes de prueba que señalen dependencias no cerradas

## Requerimientos de entrada
- Objetivo de testing
- DSP (id/versión/ruta)
- GitLab id
- Superficies de prueba (UI, API, Data, Performance, Security, etc.)
- Artefactos disponibles (documentos upstream, especificaciones)
- Decisiones upstream (gates aprobados, líneas base)
- Para publicación: `GITLAB_PAT` (solo runtime), `kb_local_path` y `kb_gitlab_url`

## Plantillas y contratos
- Registros operativos en `templates/`: `gate-report.yaml` (especialistas escriben como gate_proposal; orquestador lee)
- Son registros operativos sin `type` OKF
- Migración desde 5.1 en `resources/contracts/common-contract.yaml`

## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
