# Contrato — innovation-requirements-handoff

**Gate:** G6. **Output:** `requirements-handoff.md`. **Schema operativo:** `gate-evidence.yaml`.

## Input
- initiative_id, scenario, objective, target_users, constraints, evidence_refs, preceding_gate_refs.
- Para Brownfield/Evolution: baseline existente, owners, capacidades y restricciones conocidas; si faltan, registrar gap y no asumirlas.

## Output
- `requirements-handoff.md` con `type: SOL` cuando exista propuesta conceptual; mantener investigación cruda/brainstorming en `.iap_kbm/solution-ideation/runs/<run-id>/`.
- `gate-evidence.yaml`: skill, gate, outcome, evidence_paths, issues, reviewer, gate_status (inicialmente PENDING; lo fija approve-gate).
- Referencias de trazabilidad: oportunidad → problema → ideas → concepto → hipótesis → decisión → handoff.

## Regla de encadenamiento
No consumir un output como aprobado por mera existencia de archivo. Verificar aprobación humana y referencias antes de iniciar el siguiente skill.
