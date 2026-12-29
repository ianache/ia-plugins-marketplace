# Technical Guidance — Orchestrator Skill

## DAG Construction Logic

The DAG is **mode-independent**: all modes (greenfield, brownfield, evolution, regression) use the same graph structure.

```
G0 (Scope) ↓
T01 (Context Analysis) ↓
G1 (Impact Ready) ↓
  ├→ T02 (Collection Design) → G2
  └→ T03 (Test Data) → G3
       ↓
       T04 (Automation) → G4 → T05 (Review) → G5 → T06 (Execute) → G6
```

**Key property:** T02 and T03 execute in **parallel after G1 approval**. T04 waits for both G2 and G3 (collected from both T02 and T03).

### Parallelization

**Before G1:** Sequential (G0 → T01 → G1). Can start immediately.

**After G1:** T02 and T03 can run simultaneously:
```python
task_dag = {
    'T01': [],
    'T02': ['T01'],
    'T03': ['T01'],
    'T04': ['T02', 'T03'],  # Waits for both
    'T05': ['T04'],
    'T06': ['T05']
}
```

### Greenfield Example DAG

Product: `cgo`, Service: `customer-service`, Mode: `greenfield`

```yaml
run_id: RUN-20261211-001
mode: greenfield

tasks:
  - id: T01
    skill: postman-context-impact-analyzer
    owner: qa-agentic-test-engineer
    version: 0.1.0
    inputs:
      fdt: "artifacts/FDT-001-registrar-distribuidor.md"
      openapi: "artifacts/openapi.json"
      qtd: "artifacts/QTD-001.md"
      tc_list: ["TC-001", "TC-002", "TC-003"]
    gate_id: G1
    
  - id: T02
    skill: postman-collection-designer
    owner: qa-agentic-test-engineer
    version: 0.1.0
    depends_on: [T01]
    inputs_ref: T01  # Receives automation-context.yaml, test-impact-matrix.yaml
    gate_id: G2
    
  # ... T03–T06 similarly

dag:
  T01: []
  T02: [T01]
  T03: [T01]
  T04: [T02, T03]
  T05: [T04]
  T06: [T05]
```

## Gate Initialization

Each gate Gj (j=0..6) is initialized with:

1. **Criteria:** Human-readable acceptance condition
2. **Checks:** List of automated verifications (name, type, evidence)
3. **Proposal:** Result of running checks (READY/CONDITIONAL/NOT_READY)
4. **Decision:** Awaiting human approval (initially null)

### Example: G0 Initialization

```yaml
gates:
  - id: G0
    task: orchestrator
    status: proposed
    criteria: "Scope and authorization approved"
    
    checks:
      - name: branch_authorized
        type: "automated"
        status: pass
        evidence: "git rev-parse --abbrev-ref HEAD = feature/postman-test-automation"
        
      - name: sources_resolved
        type: "automated"
        status: pass
        evidence: "FDT fetch: OK; OpenAPI fetch: OK; QTD fetch: OK"
        
      - name: permissions_granted
        type: "automated"
        status: pass
        evidence: "execute=true, approve_gates=true, create_collection=true"
    
    proposal:
      result: READY  # Based on checks
      checks_passed: 3
      checks_failed: 0
      timestamp: "2026-12-11T10:00:00Z"
      proposed_by: orchestrator
      evidence_ref:
        - "execution-plan.yaml"
        - "task-ledger.yaml"
        - "gate-register.yaml"
    
    decision:
      result: null  # Awaiting human
      decision_ref: null  # Will be: "human:qa-lead"
      timestamp: null
      notes: null
      
    deferred_items: []  # Empty: no blockers
```

## Task Assignment

Each task receives:
- **Input sources:** Explicit paths or references to prior task outputs
- **Owner:** Actor responsible (default: propagated from authorization)
- **Skill version:** Always 0.1.0 for MVP 1
- **Gate ID:** Which gate this task feeds

### Assignment Logic

```python
def assign_tasks(mode, sources, actor, fdt_list, tc_list):
    tasks = []
    
    # T01: Always first
    tasks.append({
        'id': 'T01',
        'skill': 'postman-context-impact-analyzer',
        'owner': actor,
        'inputs': {
            'fdt': sources['fdt'],
            'openapi': sources['openapi'],
            'qtd': sources.get('qtd'),
            'tc_list': tc_list,
            'mode': mode,
            'baseline': sources.get('baseline_collection') if mode in ['brownfield', 'evolution'] else None
        },
        'gate_id': 'G1'
    })
    
    # T02, T03 (parallel, depend on T01)
    for skill_id, skill_name in [('T02', 'postman-collection-designer'), ('T03', 'postman-test-data-manager')]:
        tasks.append({
            'id': skill_id,
            'skill': skill_name,
            'owner': actor,
            'depends_on': ['T01'],
            'inputs_from': 'T01',  # Receives T01 outputs
            'gate_id': f'G{i+1}'
        })
    
    # T04 (waits for T02 and T03)
    tasks.append({
        'id': 'T04',
        'skill': 'postman-test-case-automator',
        'owner': actor,
        'depends_on': ['T02', 'T03'],
        'gate_id': 'G4'
    })
    
    # T05, T06 (sequential)
    tasks.append(...) # T05, depends on T04, gate G5
    tasks.append(...) # T06, depends on T05, gate G6
    
    return tasks
```

## Error Handling and Blocking

**Three levels of blocking:**

1. **Missing Source:** Source cannot be resolved
   - Action: Set gate proposal `result: UNCERTAIN`
   - Deferred item: `"fetch_fdt from {source_path}"`
   - Decision required: `decision_ref: "human:qa-lead"` to continue or abort

2. **Incompatible Mode:** Mode (e.g., evolution) requires baseline, but no baseline available
   - Action: Set gate proposal `result: NOT_READY`
   - Block: ALL downstream tasks (T01–T06 cannot start)
   - Decision required: Confirm baseline commit or switch to greenfield

3. **Failed Checks:** Branch wrong, permissions denied
   - Action: Set gate proposal `result: NOT_READY`
   - Block: T01 and all downstream
   - Decision required: Fix branch, grant permissions, or abort

## Minimal Greenfield Example

**Input:**
```json
{
  "product": "test",
  "microservice": "test-service",
  "mode": "greenfield",
  "branch": "feature/postman-test-automation",
  "commit_sha": "abc1234567",
  "sources": {
    "fdt": {"id": "FDT-001", "endpoint": "/distributors", "method": "POST"},
    "openapi": {"info": {"title": "Test API"}},
    "tc_list": ["TC-001"]
  },
  "permissions": {"execute": true, "approve_gates": true, "create_collection": true}
}
```

**Expected execution-plan.yaml structure (excerpt):**
```yaml
run_id: RUN-20261211-001
mode: greenfield
product: test
microservice: test-service

tasks:
  - id: T01
    skill: postman-context-impact-analyzer
    owner: qa-agentic-test-engineer
    inputs:
      fdt_list: [{"id": "FDT-001", "endpoint": "/distributors"}]
      tc_list: ["TC-001"]

dag:
  T01: []
  T02: [T01]
  T03: [T01]
  T04: [T02, T03]
  T05: [T04]
  T06: [T05]

gates:
  - id: G0
    task: orchestrator
    proposal:
      result: READY
```

**G0 Gate Register (G0 proposed, awaiting human):**
```yaml
gates:
  - id: G0
    proposal:
      result: READY
      timestamp: "2026-12-11T10:00:00Z"
    decision:
      result: null
      decision_ref: null
```

---

**Specification:** `postman-test-automation-spec-v0.1.0.md` section 7, 15
