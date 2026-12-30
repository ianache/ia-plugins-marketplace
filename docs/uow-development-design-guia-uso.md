# Guía de uso: uow-development-design

Esta guía explica cómo usar el plugin `uow-development-design` (v0.5.x) para convertir una **User Story (US)**, el **diseño de API** y el **diseño de BD** en **Unidades de Trabajo (UOW)** asignables a un developer que trabaja con un agente de IA.

Está pensada para quien opera el plugin por primera vez. Para la referencia técnica completa (checks, tipos OKF, limitaciones) consulta `plugins/uow-development-design/DOCUMENTACION.md`.

---

## 1. Qué problema resuelve

Los handoffs que ya existen (`HCB`, `web-development-handoff`, `mobile-development-handoff`, `data-handoff.yaml`, `DSP`, `SSP`) se organizan por superficie, por servicio o por backlog. Ninguno define **la unidad que se entrega a un solo developer**.

La UOW es un **slice vertical** de una US: el API, los datos y la lógica de un comportamiento completo que una persona con su agente puede terminar. Una US puede dar una o varias UOW.

| La UOW **sí** | La UOW **no** |
| :--- | :--- |
| Define alcance y límites de una unidad asignable | Redefine requisitos, contratos de API ni modelos de datos |
| Enlaza operaciones de API y objetos de datos exactos | Inventa operaciones, campos o tablas (eso queda como brecha) |
| Fija repositorio, commit base, rutas permitidas y prohibidas | Sustituye al `HCB` ni al Development Context Pack de cada plugin |
| Entrega un plan verificable para el agente | Ejecuta el desarrollo ni asigna a la persona |

La UOW **referencia** por ID y versión lo que producen otros plugins (`US`, `DSP`, `SSP`, `FDT`, `API`, `LDM`, `PDM`, `DBM`, `HOF`, `WEB`, `MOB`, `HCB`, `ADR`). No lo copia.

---

## 2. Conceptos clave

- **Orquestador**: `uow-orchestrator`. Planifica el grafo de tareas, autoriza a cada especialista, evalúa los gates y custodia la aprobación humana. Es el único que puede dar un gate por bueno.
- **Especialistas**: seis skills que producen documentos. Ninguno emite `PASS`; cada uno entrega una *propuesta de gate* y el orquestador decide.
- **Gate**: punto de control con criterios verificables. Si no hay evidencia, el check queda en `UNCERTAIN` o `FAIL`. No hay PASS parcial.
- **Run**: estado operativo del plan en `.iap_kbm/uow-development-design/runs/`. Solo lo escribe el orquestador.
- **Paquete**: los documentos finales de cada UOW en `./management/uows/`, con su manifiesto `uow-package.yaml`.
- **Digest**: huella del paquete. La aprobación humana de la UOW queda ligada a ese digest; si cambia cualquier documento, la aprobación deja de valer.

---

## 3. Modalidades

| Modo | Cuándo usarlo | Efecto |
| :--- | :--- | :--- |
| `GREENFIELD` | Sistema nuevo, sin código que analizar | El UCM propone la estructura destino a partir de ADR y convenciones. |
| `BROWNFIELD` | Cambio sobre código existente | Exige línea base (`--baseline-ref` y `--baseline-commit`). El UCM analiza el código de la zona a tocar. |
| `EVOLUTION` | Cambio sobre un sistema en producción | Como Brownfield, más compatibilidad hacia atrás, regresión y plan de rollback. |

En Brownfield y Evolution, `--baseline-repo <ruta>` hace que G0 compruebe con `git cat-file -e <commit>^{commit}` que el commit existe (check `baseline-commit-exists`). Sin esa ruta, solo se verifica que los datos estén declarados.

---

## 4. Flujo completo

```
G0 → T01 contexto → T02 slice → expand → { T03 contratos ‖ T04 código } → T05 plan del agente → T06 revisión → T07 aprobación humana
```

```mermaid
flowchart LR
  G0{{G0}} --> T01[T01 contexto]
  T01 --> T02[T02 slice]
  T02 --> EX{{expand por UOW}}
  EX --> T03[T03 contratos]
  EX --> T04[T04 código]
  T03 --> T05[T05 plan del agente]
  T04 --> T05
  T05 --> T06[T06 revisión]
  T06 --> T07[T07 aprobación humana]
```

### Tareas y especialistas

| Tarea | Skill | Gate | Entregable |
| :-- | :-- | :-- | :-- |
| T01 | `uow-context-assembler` | `CONTEXT_GATE` | `UCX` |
| T02 | `uow-slice-designer` | `SLICE_GATE` | `UOW` |
| T03-<UOW> | `uow-contract-binder` | `BINDING_GATE` | `UCB` |
| T04-<UOW> | `uow-codebase-mapper` | `CODEBASE_GATE` | `UCM` |
| T05-<UOW> | `uow-agent-execution-planner` | `AGENT_PLAN_GATE` | `UAP` |
| T06-<UOW> | `uow-readiness-reviewer` | `READINESS_GATE` | `UWR` |
| T07-<UOW> | `uow-orchestrator` | `UOW_READY_GATE` | aprobación del paquete |

T01 y T02 son únicas para la US. Las tareas T03 a T07 se crean **una cadena por UOW** cuando se ejecuta `expand`.

---

## 5. Paso a paso

Todos los comandos se ejecutan desde la raíz del proyecto que contiene `management/` y `.iap_kbm/`. La forma general es:

```
python plugins/uow-development-design/skills/uow-orchestrator/scripts/uow_orchestrator.py <comando> [opciones]
```

Abreviamos `uow_orchestrator.py` como `orq` en lo que sigue.

### Paso 1. Inicializar el plan

```
orq init --plan-id P1 --us-id US-001 --us-version 1.0.0 --us-path <ruta-a-la-US> --objective "Permitir el alta de clientes" --mode GREENFIELD
```

Opciones relevantes:

| Opción | Obligatoria | Descripción |
| :-- | :-: | :-- |
| `--plan-id` | sí | Identificador del plan |
| `--us-id`, `--us-version`, `--us-path` | sí | Qué US se parte y dónde está |
| `--objective` | sí | Objetivo en una frase |
| `--mode` | sí | `GREENFIELD`, `BROWNFIELD` o `EVOLUTION` |
| `--baseline-ref`, `--baseline-commit` | en Brownfield y Evolution | Línea base verificable |
| `--baseline-repo` | no | Repositorio git donde verificar que el commit existe |
| `--dsp-id` | no | DSP de origen, si la US viene de uno |
| `--scope-json` | no | Ruta a un archivo JSON con el alcance (no el JSON en línea) |
| `--max-parallel` | no | Número máximo de tareas en paralelo |
| `--halt-scope` | no | `all` o `dependents`: qué se detiene ante un fallo |

### Paso 2. Verificar G0

```
orq g0
```

G0 comprueba que el grafo sea un DAG válido, que las entradas estén identificadas y que los criterios estén definidos. No avanza el plan por sí solo: si G0 falla, corrige la inicialización y vuelve a ejecutar `init`.

### Paso 3. Ejecutar una tarea (ciclo autorizar, iniciar, completar, gate)

Cada especialista se ejecuta en cuatro pasos. El orquestador nunca deja que un especialista trabaje sin autorización.

```
orq eligible                                   # qué tareas pueden ejecutarse ahora
orq authorize --task T01                       # autoriza y devuelve un auth-id
orq start --task T01 --auth-id <auth-id>       # marca la tarea como iniciada
# ... el especialista produce sus documentos ...
orq complete --task T01 --output <ruta>        # registra las salidas (--output se puede repetir)
orq gate --task T01 --checks <checks.json> --pack <raiz>
```

Notas importantes:

- `authorize` acepta `--ttl-minutes` (por defecto 240). Una autorización caducada obliga a repetir el paso.
- `verify-authorization --task T01 --auth-id <id>` comprueba una autorización sin iniciar la tarea.
- El archivo de `--checks` puede ser una lista o `{"checks": [...]}`, y es la salida de `check_uow_package.py`.
- Con `--pack`, el orquestador ejecuta `check_uow_package.py` por su cuenta. **Su resultado manda** sobre cualquier `PASS` declarado en el JSON; un PASS que lo contradiga se ignora (queda como `declared_result_ignored` en la evidencia).
- Un `FAIL` o `UNCERTAIN` declarado siempre se acepta.

### Paso 4. Expandir la US en UOW

Cuando T02 está `COMPLETED` y `SLICE_GATE` ha dado PASS:

```
orq expand --uows UOW-001,UOW-002 --depends UOW-002=UOW-001
```

- `expand` solo se acepta **una vez**. Una nueva partición exige un plan nuevo.
- `--depends UOW-002=UOW-001` fija el **orden de desarrollo**, no el de diseño.
- Tras expandir, cada UOW avanza por su cadena. T03 y T04 corren en paralelo; T05 espera a las dos.

### Paso 5. Ejecutar la cadena de cada UOW

Repite el ciclo del paso 3 para `T03-UOW-001`, `T04-UOW-001`, `T05-UOW-001` y `T06-UOW-001`. Luego llega el paso 6.

Si una UOW tiene dependencias, sus tareas no se eligen hasta que sus predecesoras tengan gate aprobado. `eligible` te dice qué toca.

### Paso 6. Generar el paquete

```
python plugins/uow-development-design/skills/uow-orchestrator/scripts/uow_package.py build --root ./management/uows --uow UOW-001
python plugins/uow-development-design/skills/uow-orchestrator/scripts/uow_package.py verify --root ./management/uows --uow UOW-001
```

`build` genera `uow-package.yaml` (manifiesto v2) con los documentos, el digest y el bloque `execution`: punto de entrada (UAP), perfil y plugins requeridos, repositorio, rutas permitidas y prohibidas, condiciones de parada, protocolo de desviaciones y criterios de terminado. `verify` valida el digest y que `execution` coincida con los documentos.

Un manifiesto anterior a v2 **falla cerrado**: hay que regenerarlo con `build`.

### Paso 7. Aprobación humana (T07)

```
orq authorize --task T07-UOW-001 --human-approval <aprobacion.json> --artifact-revision <digest>
orq gate --task T07-UOW-001 --checks <checks.json> --human-approval <aprobacion.json> --pack ./management/uows
```

El archivo de aprobación es JSON:

```json
{
  "approved": true,
  "actor": "human:<id>",
  "evidence_ref": "<MR o ticket>",
  "artifact_revision": "<digest>"
}
```

El `artifact_revision` es el digest que el gate calculó para las salidas. Queda registrado en `evidence/UOW_READY_GATE/<tarea>-attempt<N>.yaml` tras la primera evaluación; cópialo de ahí.

**Regla clave:** la primera evaluación de `UOW_READY_GATE` sin aprobación válida deja la tarea en `BLOCKED` y abre una intervención humana (`human_intervention`). Para reevaluar:

```
orq human --id <HI-id> --decision REVALIDATE --evidence <referencia> --note "<motivo>"
orq gate --task T07-UOW-001 --checks <checks.json> --human-approval <aprobacion.json>
```

Una decisión humana **no equivale a PASS**: el gate se vuelve a evaluar.

Hasta que T07 tenga aprobación válida, la UOW **no se asigna a nadie**. La asignación es responsabilidad de Gestión.

---

## 6. Comandos de control

| Comando | Para qué sirve |
| :-- | :-- |
| `status` | Estado del plan: tareas, gates y bloqueos |
| `eligible` | Tareas que pueden ejecutarse ahora |
| `reopen --task <T> --reason "..."` | Reabre una tarea completada para corregirla |
| `invalidate --tasks T03-UOW-001,T04-UOW-001 --reason "..."` | Invalida tareas y las que dependen de ellas |
| `waive --task <T> --waiver <ruta>` | Dispensa un check. **Ningún gate admite waiver**, así que este comando no está disponible en la práctica para los gates del plugin |
| `cancel --task <T> --justification "..." --evidence <ref>` | Cancela una tarea con justificación y evidencia |
| `human --id <HI> --decision <D> --evidence <ref>` | Registra una decisión humana sobre una intervención |

---

## 7. Checks deterministas

Cada gate tiene checks `script` que se pueden ejecutar a mano:

```
python plugins/uow-development-design/skills/<skill>/scripts/check_uow_package.py --root <dir> --profile <perfil> [--uow UOW-001]
```

| Perfil | Gate |
| :-- | :-- |
| `context` | `CONTEXT_GATE` |
| `slice` | `SLICE_GATE` |
| `binding` | `BINDING_GATE` |
| `codebase` | `CODEBASE_GATE` |
| `agent-plan` | `AGENT_PLAN_GATE` |
| `readiness` | `READINESS_GATE` |
| `ready` | `UOW_READY_GATE` |

Checks por gate:

| Gate | Checks `script` |
| :-- | :-- |
| `CONTEXT_GATE` | `sources-versioned`, `claims-separated`, `unknowns-listed`, `mode-baseline-consistent` |
| `SLICE_GATE` | `criteria-assigned-to-uow`, `uow-boundaries-defined`, `dependencies-acyclic`, `uow-traces-to-us` |
| `BINDING_GATE` | `api-operations-resolved`, `db-objects-resolved`, `api-db-consistent`, `contract-versions-pinned` |
| `CODEBASE_GATE` | `repo-ref-pinned`, `allowed-paths-defined`, `forbidden-zones-defined`, `baseline-analysis-present`, `compat-and-rollback-present` (solo exige contenido en EVOLUTION) |
| `AGENT_PLAN_GATE` | `steps-verifiable`, `tests-before-code`, `stop-conditions-defined`, `deviation-protocol-present`, `no-secrets`, `dod-measurable` |
| `READINESS_GATE` | `package-complete`, `traceability-complete`, `reviewer-independent-of-author`, `open-questions-handled` |
| `UOW_READY_GATE` | `package-digest-matches`, `review-recommendation-ready`, más la aprobación humana |

Además, cada gate suma checks `independent-review` (conflictos, tamaño asignable, contratos inventados, ADR, acciones destructivas, alcance inventado). Estos los evalúa un revisor distinto del autor de la tarea.

---

## 8. Documentos que se producen

| Sigla | Nombre | Contenido clave |
| :-- | :-- | :-- |
| `UCX` | UOW Context Pack | Insumos con versión; hechos, inferencias, supuestos y desconocidos; criterios de la US; línea base |
| `UOW` | Unit of Work | Objetivo, alcance (incluye y excluye), criterios cubiertos, dependencias, criterios de terminado, dimensión, riesgos, handoff a QA |
| `UCB` | UOW Contract Binding | Operaciones de API, objetos de datos, mapeo API→columna, brechas |
| `UCM` | UOW Codebase Map | Repositorio, rutas permitidas y prohibidas, ADR, análisis del código existente |
| `UAP` | UOW Agent Execution Plan | Pasos con prueba primero, verificación, condiciones de parada, protocolo de desviaciones |
| `UWR` | UOW Readiness Review | Hallazgos, alcance inventado, recomendación propuesta |

Rutas canónicas, sin run-id:

```
./management/uows/UCX-NNN-<slug>.md
./management/uows/UOW-NNN-<slug>.md
./management/uows/UOW-NNN/          # UCB, UCM, UAP, UWR y uow-package.yaml
```

El ciclo de vida de la UOW va en `scope_state`: `DRAFT`, `IN_REVIEW`, `READY_FOR_ASSIGNMENT`, `SUPERSEDED`. El campo `status` queda para el estado documental.

---

## 9. Trabajar con el agente: Claude Code y Superpowers

El `UAP` es neutral. El perfil `claude-code-superpowers` añade:

- Un plan en formato `writing-plans`: tareas pequeñas, archivos exactos, prueba primero, comando de verificación y commit. Se ejecuta con `superpowers:subagent-driven-development` o con `superpowers:executing-plans`.
- Un brief para el `CLAUDE.md` del repositorio con los límites, las reglas de parada y el flujo sugerido.

Si Superpowers no está instalado, el perfil neutral sigue siendo válido.

---

## 10. Errores frecuentes

| Síntoma | Causa probable | Qué hacer |
| :-- | :-- | :-- |
| `plan no inicializado: ejecutar init` | Se llamó a un comando antes de `init` | Ejecuta `init` primero |
| Brownfield rechazado en `init` | Faltan `--baseline-ref` o `--baseline-commit` | Declara la línea base |
| `baseline-commit-exists` falla | El commit no existe en el repositorio indicado | Revisa el commit y `--baseline-repo` |
| `expand` rechazado | T02 no está `COMPLETED` o `SLICE_GATE` no tiene PASS | Completa T02 y su gate |
| `expand` rechazado por segunda vez | `expand` solo se acepta una vez | Crea un plan nuevo para otra partición |
| Manifiesto rechazado en `verify` | Manifiesto anterior a v2 | Regenera con `uow_package.py build` |
| T07 en `BLOCKED` | Falta aprobación humana válida | Registra la aprobación y reevalúa con `human` y `gate` |
| La aprobación deja de valer | Cambió un documento del paquete | Vuelve a generar el paquete y pide nueva aprobación |
| Un `PASS` declarado no cuenta | El orquestador ejecutó el check y dio otro resultado | Corrige el documento; el resultado del check manda |
| Autorización rechazada | Caducó el TTL | Repite `authorize` |

---

## 11. Limitaciones conocidas

- Los tipos `UOW`, `UCX`, `UCB`, `UCM`, `UAP` y `UWR` están aprobados en STD-OKF-001 v0.4.0-stable.
- Los checks `independent-review` requieren un `reviewer` (`human:<id>` o `agent:<skill>`) distinto del autor de la tarea y del orquestador. El plugin **registra** esa declaración, pero no puede verificar quién es la persona.
- No se ha probado contra una invocación real de agentes en Claude Code: los scripts y el estado se han probado de forma aislada.
- La plantilla Task-Dev de project-management dice hoy "una US = una unidad, sin tareas". Enlazar la UOW con ese issue requiere un cambio aparte en project-management.
- Una nueva partición de la US en UOW exige un plan nuevo, porque `expand` es de una sola vez.

---

## 12. Verificación del propio plugin

```
python -m pytest plugins/uow-development-design/tests
python -m pytest plugins/uow-development-design/skills/<skill>/tests
```
