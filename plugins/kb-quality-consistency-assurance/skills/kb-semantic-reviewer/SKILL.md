---
name: kb-semantic-reviewer
description: Revisar contradicciones y duplicidades semánticas con evidencias. Usar cuando se requiera esta función en un workflow de aseguramiento de KB.
metadata:
  version: "0.4.0"
---
# kb-semantic-reviewer

## Propósito
Revisar contradicciones y duplicidades semánticas con evidencias.

## Entradas contractuales
`document excerpts, artifact_index.yaml, policy_profile.yaml`. Las entradas deben estar ancladas a repositorio, rama y commit SHA; registrar ausencias como BLOCKED, sin inventar evidencia.

## Procedimiento
Comparar afirmaciones en contexto, registrar citas exactas y confidence, separar hipótesis de hallazgos confirmados.

## Salidas contractuales
`semantic-findings.yaml, semantic-review-gate.yaml`. Producir los artefactos dentro de `.iap_kbm/kb-quality-consistency-assurance/runs/<run_id>/`; documentos Markdown conceptuales con frontmatter OKF v0.2 y perfil corporativo cuando aplique; YAML operativo no es un documento OKF.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill valida calidad de artefactos de orquestadores upstream. Si alguno procede bajo `x-condition: waived-upstream`, registrar en ledger y bloquear certificaciones que dependan de esa línea base.

## Reglas obligatorias
- Respetar la fuente de verdad Git; MCP y WebDAV son vistas de lectura, no fuentes autoritativas.
- No alterar archivos gobernados ni hacer commit/merge sin autorización humana explícita.
- Adjuntar evidencia verificable (ruta, revisión SHA, sección/línea o excerpt y hash cuando esté disponible).
- Separar `confirmed`, `suspected` y `unverified`; el análisis LLM por sí solo no convierte una sospecha en bloqueo definitivo.
- Ejecutar el gate de salida solo tras producir sus entradas. Los gates no son prerrequisitos de las tareas que evalúan.
- Tratar `STD-OKF-001` como perfil corporativo versionado: la copia vigente es `standards/STD-OKF-001-v0.4.0-stable.md` (estable, aprobada).

## Recursos
- `../../references/contracts.md`
- `../../references/gates.md`
- `../../references/policy.md`
