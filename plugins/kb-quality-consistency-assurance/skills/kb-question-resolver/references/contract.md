# Contrato de kb-question-resolver

## Modo `question-response` (orquestador)

Fases ejecutadas en orden. Cada fase requiere las salidas de la anterior; la fase 3 además requiere la decisión humana.

| Fase | Gate evaluador | Entradas | Salidas |
|---|---|---|---|
| 1 Explorar | — | `question.yaml`, `source_manifest.yaml`, `artifact_index.yaml`, `dependency_map.yaml` | `question-research.yaml` |
| 2 Proponer | — | `question-research.yaml`, `policy_profile.yaml` | `answer-candidates.yaml` |
| HIL 1 | — | `answer-candidates.yaml` | `answer-hil.yaml` (elección o texto del humano) |
| 3 Evaluar impacto | G5 (Change Impact) | `answer-hil.yaml`, `dependency_map.yaml`, documentos afectados | `answer-impact-report.md`, `answer-impact-gate.yaml` |
| HIL 2 | — | `answer-impact-report.md` | `approved: true` o rechazo, registrado por el orquestador |
| Aplicación | G6 (Publication Readiness) | Delta aprobado | Parche o MR para revisión. Sin publicación automática |

G5 se reutiliza sin crear un gate nuevo. Su condición de paso es: impactos, obsolescencia y cambios de publicación evaluados. Un fallo de G5 bloquea la aplicación.

## Entrada desde un registro KQ

Cuando la pregunta llega como registro KQ v1 (`plugins/kq/kq-v1.schema.json`, STD-KQ-001), el orquestador la valida con `python -m iap_kbm_core.kq check kq.yaml` y deriva las entradas con `python -m iap_kbm_core.kq to-question kq.yaml --out-dir <carpeta>`:

| `question.yaml` / `source_manifest.yaml` | KQ |
|---|---|
| `question_id` | `id` |
| `asked_by` | `asked_by.actor` |
| `question` | `question.text` |
| `context.task_ref` | `origin_task.artifact_ref` |
| `context.related_paths` | `subjects[].path` |
| `context.deadline` | `due` |
| `kq_ref` | `id` |
| `source_manifest.yaml` (`repository`, `branch`, `commit_sha`) | sujeto con `primary: true` |

Tras HIL 1 el orquestador copia la respuesta y la disposición elegidas a `answer` y `disposition` del KQ (`decided_by` humano), y tras la fase 3 enlaza `impact.report_ref` e `impact.gate_ref`.

## `question.yaml`
```yaml
schema_version: '1.0'
question_id: Q-0001
asked_by: agente-requisitos      # agente o skill que pregunta
question: 'Texto de la pregunta'
context:
  task_ref: 'referencia de la tarea de origen'
  related_paths: []              # rutas sugeridas por el agente; no son evidencia
  deadline: null
kq_ref: null                     # id del KQ cuando la pregunta llega por STD-KQ-001
```

## `question-research.yaml`
```yaml
schema_version: '1.0'
question_id: Q-0001
source:
  source_id: kb-cl2
  commit_sha: '<full-commit-sha>'
evidence:
  - id: E-001
    path: requirements/US-001.md
    location: 'section:2'
    excerpt: 'Texto literal mínimo necesario'
    hash: 'sha256:<hash>'
gaps:
  - 'No existe documento que defina el término X'
condition: complete                 # complete|partial|blocked
```

## `answer-candidates.yaml`
```yaml
schema_version: '1.0'
question_id: Q-0001
candidates:
  - candidate_id: C-1
    answer: 'Respuesta propuesta'
    evidence_refs: [E-001]
    condition: confirmed            # confirmed|suspected|unverified
    confidence: 0.80
    kb_delta:
      - action: amend            # create|amend
        path: requirements/US-001.md
        doc_type: null           # tipo OKF aprobado; obligatorio si action=create
        summary: 'Qué cambiaría'
    risks: []
  - candidate_id: C-2
    # ...
recommended: null                # el skill no decide; el humano elige
```

## `answer-hil.yaml`
```yaml
schema_version: '1.0'
question_id: Q-0001
decision:
  mode: candidate                # candidate|custom
  candidate_id: C-1              # obligatorio si mode=candidate
  custom_answer: null            # obligatorio si mode=custom
rationale: 'Por qué se elige esta opción'
decided_by: null                 # persona autorizada; el skill no la inventa
approved: false                  # solo el humano lo cambia a true tras HIL 2
```

## `answer-impact-gate.yaml`
```yaml
gate_id: G5
condition: blocked                  # passed|failed|blocked|pending_approval
verdict: NOT_READY               # READY_FOR_APPROVAL|CONDITIONAL|NOT_READY|UNCERTAIN
producer_tasks: [T-IMP-001]
required_outputs: [answer-impact-report.md]
evidence: [E-001]
blocking_findings: []
reviewed_by: null
```

## `answer-impact-report.md`
Documento OKF con frontmatter de `templates/deliverable.md` del plugin de referencia. Incluye `type` aprobado en STD-OKF-001 vigente, `ciclo de vida: draft` y `sources[]` con los mismos `evidence` del `question-research.yaml`. Secciones: resumen, decisión HIL recibida, tabla de documentos afectados (ruta, clasificación, cambio propuesto, evidencia), contradicciones, duplicados, riesgos y recomendación. Nunca lleva `approved: true`.
