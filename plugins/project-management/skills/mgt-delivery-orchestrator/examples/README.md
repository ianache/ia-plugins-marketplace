# Ejemplo de mgt-delivery-orchestrator

```text
python scripts/workflow.py init --workspace . --run-id 2026-W43 --scenario cadence --justification "ciclo semanal de riesgos e informe"
python scripts/workflow.py approve-gate --workspace . --run-id 2026-W43 --gate G0 --actor human:ana --evidence scope.md
```

Bloqueo de ejemplo: aprobar G5 sin G4 aprobado => `ERROR: gates previos sin aprobar: G4`.
