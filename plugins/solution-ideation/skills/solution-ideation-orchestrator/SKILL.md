---
name: solution-ideation-orchestrator
description: Usar para planificar, coordinar y gobernar ideación e innovación de soluciones nuevas o existentes, activando seis skills especializados, contratos y gates antes del handoff a requirements-engineering.
metadata:
  version: "0.7.0"
---

# Solution Ideation Orchestrator

## Objetivo
Maximizar exploración creativa y aprendizaje validable sin confundir ideación con requisitos aprobados. Coordinar seis skills; no ejecutar todo por defecto ni reemplazar su especialización.

## Activación y escenarios
- **Greenfield**: oportunidades → problemas → divergencia → conceptos → experimentos → handoff.
- **Brownfield**: recuperar As-Is y evidencia del producto antes de replantear oportunidades.
- **Evolution**: contrastar hipótesis y compatibilidad con capacidades existentes; conservar alternativas.
- **Exploración aislada**: puede generar ideas sin handoff; documentar gates omitidos y motivo, no simular aprobación.

## Ejecución
1. Recibir objetivo, audiencia, producto, problema inicial y fuentes. Registrar incertidumbres y criterios de innovación.
2. Ejecutar `python skills/solution-ideation-orchestrator/scripts/workflow.py init --run-id <run-id> --scenario <greenfield|brownfield|evolution|isolated>` (núcleo STD-RUN-001). Crea `.iap_kbm/solution-ideation/runs/<run-id>/` con `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml` y `events.jsonl`; hipótesis y backlog de ideas van como evidencia en `tasks/<Tx>/evidence/`.
3. Aplicar G0: scope, contexto, límites éticos y autorización para investigar/experimentar.
4. Asignar a cada skill el contrato en `references/workflow-contract.md`, y comprobar evidencia de salida.
5. En G1–G5 solicitar revisión humana cuando proceda; `READY` técnico no equivale a `APPROVED` en `gates.yaml`.
6. Solo activar `innovation-requirements-handoff` con concepto seleccionado por humano y evidencia o incertidumbre explícita; bloquear G6 si falta decisión.
7. Entregar a `requirements-engineering` una propuesta SOL en borrador + `handoff.yaml` y fuentes, **no** User Stories aprobadas ni RCP ficticio. El receptor reconstruye RCP y valida requisitos.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este pack es el primero en la cadena de gobernanza epistémica: produce DSP/SSP que son línea base para `ddd-domain-design` y otros downstream. Los documentos que genera se promocionan a `stable` al cierre de gates finales y son línea base upstream. Si un orquestador downstream continúa sin aprobar el gate final de este run, registrar en su `ledger.yaml` que procede bajo `x-condition: waived-upstream`.

## Gates
G0 iniciativa y alcance; G1 oportunidades; G2 problem framing; G3 diversidad creativa; G4 conceptos y alternativas; G5 experimentos y riesgos; G6 handoff aceptable.

## Documentos y gobierno
- Operativos y control: `.iap_kbm/solution-ideation/runs/<run-id>/`.
- Propuestas conceptuales OKF: `design/ideation/<run-id>/`, `type: SOL` (Solution Proposal, aprobado en v0.4.0-stable; una sola sigla para todas las etapas, indicada en `ideation_stage`). No crear otras siglas sin gobierno.
- STD-OKF-001 v0.4.0-stable es perfil objetivo; no fingir que es estable. Ejecutar `scripts/validate_okf.py` y registrar resultados.
- No publicar, fusionar MRs ni aprobar gates automáticamente. Identidad humana en YAML es declaración, no autenticación.

## Recursos
`references/workflow-contract.md`, `references/gate-checklist.md`, `references/technical-guidance.md`, `templates/`, `scripts/`, `examples/`, `assets/`.
