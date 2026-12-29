---
name: architecture-design-orchestrator
description: Use when planificar, encadenar y controlar gates g0–g6 is required in
  a governed architecture workflow; consumes evidence and produces traceable architecture
  artifacts under STD-OKF-001 v0.4.0-stable.
metadata:
  version: "0.5.2"
---

# architecture-design-orchestrator

## Propósito y límites
Planificar, encadenar y controlar gates G0–G6. No asumir aprobación, no inventar fuentes, no convertir hipótesis en hechos.

**Protocolo Epistémico (CA-04.3 de RF-04):** Si requiere linea base requirements-engineering o business-knowledge sin `status: stable`, propagar `x-condition: waived-upstream` a todos los documentos OKF generados (ADR, C4, etc.) y bloquear su promoción a `stable` hasta que las dependencias aguas arriba se cierren.

## Entradas obligatorias
- Requirements Context Pack, US/BR, product KB, existing ADR/ASR/C4, repos and evidence links
- Scope, assumptions, source provenance, decisions and approvals from prior gates
- Contrato anterior y evidencia de gate aprobada cuando corresponda.

## Procedimiento
1. Leer `references/contract.md`, `references/technical-guidance.md` y `references/gate-checklist.md`.
2. Inspeccionar las capacidades originales listadas abajo y ejecutar sus procedimientos especializados según el escenario, sin omitir criterios de aceptación.
3. Separar FACT / INFERENCE / ASSUMPTION / UNKNOWN, con procedencia trazable.
4. No genera documentos OKF. Inicializar obligatoriamente con `python scripts/workflow.py init --workspace <workspace> --run-id <run-id> --scenario <scenario>` antes de crear cualquier registro operativo. Si falla, detenerse y comunicar el error; nunca simular la inicialización. `<workspace>` es la ruta absoluta de la raíz del proyecto del usuario (la carpeta que contiene o contendrá `.iap_kbm/`): no es un nombre de proyecto o servicio ni una carpeta dentro de `.iap_kbm/`. No crear carpetas para que `init` u otro comando pasen; si la raíz no está clara, preguntar al usuario. Usar la misma ruta en todos los comandos del run.
5. Usar exclusivamente los comandos del CLI para registrar tareas, propuestas y decisiones. Ejecutar `status` y `check` tras inicializar y antes de solicitar aprobación. Consultar `--help` para cada comando.
6. Ejecutar `scripts/validate.py` sobre los Markdown; detener publicación ante incumplimientos.
7. Solicitar revisión humana de G0–G6; el skill no se autoaprueba.

## Contrato de salida
- `output-manifest.json` con `producer`, `inputs`, `outputs`, `sources`, `open_questions`, `gate`, `status`.
- Tipos OKF preferentes: ninguno; planes y gates operativos JSON/YAML.
- Si el tipo no está aprobado, conservar `draft` y bloquear publicación estable.

## Gate
G0–G6: comprobar trazabilidad, suficiencia de evidencia, decisiones pendientes y aprobación explícita del arquitecto.

## Coordinación
- G0: aprobar alcance, escenarios Greenfield/Brownfield/Evolution/Continuous Governance, fuentes y plan.
- G1: context-and-evidence-designer.
- G2: asr-and-solution-designer.
- G3: decision-governor.
- G4: conformance-assessor (si hay baseline/código verificable).
- G5: evolution-governor (si hay cambio, drift o deuda).
- G6: development-handoff (solo con artefactos aprobados).
- Las tareas G4/G5 son condicionales, pero omisiones se justifican en el plan.
- Escenarios (`python scripts/workflow.py init --scenario <s>`): `greenfield` = G1, G2, G3, G6; `brownfield` = G1, G2, G3, G4, G6 (omite G5); `evolution` = G1 a G6; `continuous-governance` es alias de `evolution`. Los gates omitidos quedan en `omissions` del plan y G6 exige su justificación (`justify-omission`).
- Cada tarea entra por el gate anterior al que cierra. Mover una tarea a `IN_REVIEW`/`DONE` exige el `output-manifest.json` del skill (`producer` y `gate` coherentes). Los gates los aprueba solo un actor `human:<nombre>`.
- Revisión humana independiente en cada gate; no registrar `approved` por ejecución de script.

## Política obligatoria de rutas y contrato de ejecución

Leer `assets/pathmap.md` y `OUTPUT-PATH-POLICY.md` en la raíz del plugin. **No inferir el destino por nombre del skill ni usar `architecture/<run-id>/`.** Antes de producir cada documento, recibir del orchestrator `workspace_root`, `document_type`, `output_dir`, `pathmap_version`, `run_id` y gate; validar que `output_dir` coincida con el mapeo de tipo OKF. ADR → `./architecture/adrs/`; ASR → `./architecture/asrs/`; los demás tipos usan el mapa. Si falta la ruta, bloquear y solicitar decisión al orchestrator. Solo una instrucción explícita del usuario permite override documentado. Verificar ruta real con `scripts/validate_pathmap.py` y metadatos con `scripts/validate_okf.py`. Entregar manifest de archivos producidos y evidencia para el gate. **Los entregables especializados nunca van a `./comsatel/`.**

### Obligaciones específicas del orchestrator

En G0 leer `assets/pathmap.md`, verificar la versión y el enrutamiento generado por el CLI en `run.yaml` (`meta.document_type_paths`) bajo `.iap_kbm/architecture-design/runs/<run-id>/`, con `document_type` y `output_dir` para cada tarea/artefacto. Antes de invocar cada skill, entregar su contrato de rutas y bloquear tipos no mapeados. En G1–G6 comprobar manifest, rutas reales, OKF y aprobación humana; registrar excepciones solicitadas explícitamente por el usuario. Solo el core Python escribe `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml` y `events.jsonl`. El orquestador y las skills no pueden crearlos, editarlos ni repararlos directamente, ni mediante shell ni herramientas de edición. Para alcance usar el comando `set-scope` del CLI. Los manifiestos de evidencia se entregan al CLI. Ante registros incompatibles, preservar evidencia y detener la corrida. No modificar el pathmap unilateralmente.

## Promoción a `stable` y reapertura

- Al ejecutar `approve-gate` con un actor `human:<id>`, el script pone `status: stable` en el frontmatter de los artefactos que cubre el gate, deja `x-condition` en `null` (si la clave existía) y registra los archivos y su hash en el registro del gate (`artifacts`). Solo cambia esas líneas del frontmatter; no toca el cuerpo ni escribe `verified`.
- Las skills especialistas dejan sus artefactos en `draft`: nunca asignan `stable`.
- `reopen-gate` (solo `human:`, con motivo) anula la aprobación: los artefactos del gate vuelven a `draft` y los gates posteriores ya aprobados quedan `at_risk` como señal. `accept-risk` (solo `human:`) registra que se acepta ese riesgo sin reabrirlos.
- `reopen-task` reabre una tarea terminada; si su gate estaba aprobado, también se reabre.
- Un artefacto aprobado que se edita después de la aprobación vuelve a `draft` y reabre su gate; el script lo detecta por hash en el siguiente comando.
- Si el gate contiene documentos `x-condition: waived-upstream` (CA-04.3), un `human:` puede aprobarlo con `approve-gate ... --waive-upstream "<justificación>"`: el gate queda `APPROVED`, esos documentos siguen en `draft` y la excepción se registra en `gates.yaml` y `ledger.yaml`. No cubre otras condiciones y G6 no la admite. Los documentos de gates posteriores heredan la marca. Para cerrar la brecha, cuando la línea base sea `stable`, quitar la marca (el gate se reabre) y volver a proponer y aprobar. El agente nunca usa esta opción sin una instrucción explícita del humano.
- `approve-gate` no autentica identidad: registra la declaración `human:` recibida. Ver `STD-OKF-001-v0.4.0-stable.md` y `scripts/workflow.py <comando> --help`.
- Gates aprobados antes de esta regla no tienen `artifacts` en su registro y sus documentos siguen en `draft`: para promoverlos, un humano ejecuta `reopen-gate` y luego `approve-gate` con su propio actor `human:<id>` (los gates posteriores quedan `at_risk` y se resuelven con `accept-risk`). Ningún agente promueve sin esa decisión.


### Evidencias de gates
Antes de generar cualquier evidencia de gate, ejecutar `workflow.py gate-evidence-path --workspace <workspace> --run-id <run-id> --gate <gate>` y escribir exclusivamente dentro del directorio devuelto. Entregar a `propose-gate --evidence` la ruta real del archivo. No generar informes de gate en la raíz del run. Requerir propuesta READY con evidencia antes de solicitar aprobación humana.
