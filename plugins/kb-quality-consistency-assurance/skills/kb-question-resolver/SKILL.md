---
name: kb-question-resolver
description: "Responder preguntas del agente explorando la KB, proponer respuestas candidatas y evaluar el impacto de la respuesta del HIL antes de aplicarla. Usar cuando se requiera responder una pregunta del agente sobre la KB, comparar respuestas candidatas o evaluar impacto de una decisión humana en un workflow de aseguramiento de KB (palabras clave: pregunta, HIL, respuesta, impacto, consistencia)."
metadata:
  version: "0.5.0"
---
# kb-question-resolver

## Propósito
Responder preguntas del agente sobre la KB en tres fases de solo lectura: explorar la evidencia existente, proponer respuestas candidatas y evaluar el impacto de la respuesta que decida el humano (HIL) sobre la KB. Este skill nunca aplica cambios; la aplicación la hace el orquestador tras la aprobación humana.

## Activación
- Modo `question-response` del orquestador, fase 1 a 3.
- Invocación directa solo para pruebas, siempre con los mismos contratos de entrada.

## Entradas contractuales
- `question.yaml`: pregunta, agente origen, contexto de la tarea y `question_id`. Si la consulta llega como registro KQ (`kq.yaml`, STD-KQ-001), `question.yaml` y `source_manifest.yaml` se derivan de él con `python -m iap_kbm_core.kq to-question kq.yaml --out-dir <carpeta>` (requiere `iap-kbm-core` 0.5.0); `question_id` es el `id` del KQ y `kq_ref` lo conserva. No se editan a mano.
- `source_manifest.yaml`: repositorio, rama y `commit_sha` completo. Todas las evidencias se anclan a ese SHA.
- `artifact_index.yaml` y `dependency_map.yaml`: producidos por `kb-structure-validator` y `kb-reference-validator`.
- `policy_profile.yaml`: reglas del perfil STD-OKF-001 vigente.
- `answer-hil.yaml` (solo fase 3): opción elegida o texto del humano, justificación y datos del aprobador.

Si falta una entrada, se registra como `BLOCKED` con el motivo. No se inventa evidencia.

## Procedimiento
1. **Explorar.** Buscar la pregunta en el índice, en los documentos relacionados, en el glosario y en las reglas. Registrar cada evidencia con ruta, SHA, sección o línea, excerpt y hash. Declarar explícitamente los huecos.
2. **Proponer.** Generar entre 2 y 3 respuestas candidatas. Cada una lleva su evidencia, su estado (`confirmed`, `suspected` o `unverified`) y el delta de KB que implicaría (documentos a crear o modificar, con su tipo OKF). Si la KB no responde, la candidata debe marcarse como `unverified` y no como hecho.
3. **Evaluar impacto.** Con la respuesta del HIL, calcular el delta de KB y aplicar las reglas de `references/impact-rules.md`: propagación, contradicciones, duplicados, estado `stable`, estructura OKF, versionado y `log.md`. Producir el veredicto por documento y el veredicto global.
4. **Detener.** Entregar el informe y esperar la aprobación humana. No escribir en la KB, no hacer commit ni MR.

## Salidas contractuales
- Fase 1: `question-research.yaml`.
- Fase 2: `answer-candidates.yaml`.
- Fase 3: `answer-impact-report.md` (documento Markdown con frontmatter OKF y tipo aprobado en STD-OKF-001 vigente) y `answer-impact-gate.yaml` (registro operativo, sin `type`).

Todos los artefactos se guardan en `.iap_kbm/kb-quality-consistency-assurance/runs/<run_id>/questions/<question_id>/`. Los registros operativos los mantiene el orquestador según `references/contract.md`.

## Registro KQ (STD-KQ-001)
- El KQ es la fuente de verdad de la consulta: quién pregunta, sobre qué documento y en qué SHA, y a qué `owner` se enruta. Este skill no lo modifica.
- Las candidatas de la fase 2 se enlazan desde el KQ (`question.candidates_ref`); el informe y el gate de la fase 3, desde `impact.report_ref` e `impact.gate_ref`. La respuesta y la disposición del KQ (`clarification`, `gap`, `contradiction`, `technical_decision`, `out_of_scope`) las registra el orquestador con la decisión humana de `answer-hil.yaml`; una candidata nunca es disposición.
- En disposición `contradiction` la fase 3 es obligatoria antes de cualquier cambio (KQ-V06).

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill valida calidad de artefactos de orquestadores upstream. Si alguno procede bajo `x-condition: waived-upstream`, registrar en ledger y bloquear certificaciones que dependan de esa línea base.

## Reglas obligatorias
- Respetar la fuente de verdad Git; MCP y WebDAV son vistas de lectura, no fuentes autoritativas.
- Separar `confirmed`, `suspected` y `unverified`. El análisis LLM por sí solo no convierte una sospecha en bloqueo definitivo.
- Una contradicción con un hallazgo `confirmed` produce `NOT_READY` y exige decisión humana explícita.
- Un documento `stable` afectado exige nueva aprobación antes de cualquier aplicación.
- Ningún resultado es aprobación. `READY_FOR_APPROVAL`, `CONDITIONAL` y `NOT_READY` son resultados técnicos; solo `approved: true` de una persona autorizada habilita la aplicación.
- Fail-closed: sin evidencia, el resultado es `UNCERTAIN` o `NOT_READY`, nunca `READY_FOR_APPROVAL`.
- No alterar archivos gobernados, no hacer commit, merge, MR ni publicación.
- Este skill no lanza otros skills ni edita el plan ni el registro de gates.
- Tratar `STD-OKF-001` como perfil corporativo versionado; la copia vigente es `standards/STD-OKF-001-v0.4.0-stable.md`.

## Recursos
- `references/contract.md`
- `references/gate-checklist.md`
- `references/impact-rules.md`
- `../../references/contracts.md`
- `../../references/gates.md`
- `../../references/policy.md`
