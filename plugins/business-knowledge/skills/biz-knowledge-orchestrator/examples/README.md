# Ejemplo de biz-knowledge-orchestrator

```text
python scripts/workflow.py init --workspace . --run-id RUN-001 --scenario greenfield
python scripts/workflow.py approve-gate --workspace . --run-id RUN-001 --gate G0 --actor human:ana --evidence scope.md
python scripts/workflow.py start --workspace . --run-id RUN-001 --task T01 --actor agent:biz
python scripts/workflow.py review --workspace . --run-id RUN-001 --task T01 --evidence business/context-packs/BCP-001.md
```

Bloqueo de ejemplo: aprobar G3 sin G2 aprobado => `ERROR: gates previos sin aprobar: G2`.
