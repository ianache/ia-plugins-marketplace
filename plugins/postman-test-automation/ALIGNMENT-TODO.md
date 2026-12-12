# Alignment To-Do: postman-test-automation Orchestrator

**Goal:** Generate orchestrator artifacts aligned to STD-RUN-001 and STD-OKF-001.

**Status:** PARTIAL - Routing corrected for T01, remaining work identified.

## Completed

✅ Orchestrator generates STD-RUN-001 artifacts:
- run.yaml, plan.yaml, gates.yaml, ledger.yaml, events.jsonl
- Versioning: plugin v0.3.0, STD-RUN-001 compliant

✅ T01 executor (postman-context-impact-analyzer):
- Corrected routing: `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T01/automation-context.yaml`
- Matches pathmap.json declaration

✅ Validation infrastructure:
- scripts/validate.py correctly delegates to iap_kbm_core validator
- OKF-001 documents validate successfully

## Remaining Work

### 1. Update remaining skill executors to match pathmap.json routing

| Skill | Current Routing | Target Routing (per pathmap.json) | File |
|-------|-----------------|-----------------------------------|------|
| T02 | testing/<svc>/collection/ | .iap_kbm/.../runs/<run-id>/tasks/T02/collection-design.yaml | postman-collection-designer/executor.py |
| T03 | testing/<svc>/data/ | .iap_kbm/.../runs/<run-id>/tasks/T03/PTA.md | postman-test-data-manager/executor.py |
| T04 | testing/<svc>/mapping/ | .iap_kbm/.../runs/<run-id>/tasks/T04/tc-request-mapping.yaml | postman-test-case-automator/executor.py |
| T05 | testing/<svc>/review/ | .iap_kbm/.../runs/<run-id>/tasks/T05/automation-review-report.yaml | postman-automation-reviewer/executor.py |
| T06 | testing/<svc>/results/ | .iap_kbm/.../runs/<run-id>/tasks/T06/normalized-results.yaml | postman-newman-executor/executor.py |

**Action:** Update each executor.py to write to correct path under `.iap_kbm/postman-test-automation/runs/<run-id>/tasks/T0x/`

### 2. Execute full workflow cycle to verify end-to-end alignment

**Current state:** Only tested `workflow.py init` (creates plan).

**Missing:** Full cycle init → start T01 → task executes → proposal → approval → next task

**Action:**
```bash
# Initialize run
workflow.py init --run-id test-e2e --scenario greenfield --microservice test-svc

# Start T01 and execute
workflow.py start --run-id test-e2e --task T01

# Verify document generated
ls .iap_kbm/postman-test-automation/runs/test-e2e/tasks/T01/

# Propose gate
workflow.py propose-gate --run-id test-e2e --gate G1

# Approve gate (HIL)
workflow.py approve-gate --run-id test-e2e --gate G1 --actor human:qa-lead

# Continue with T02, T03, ...
```

### 3. Verify STD-OKF-001 compliance for all generated documents

**Current state:** validate_okf.py works, but only T01 output verified.

**Action:** After all executors fixed, run full validation:
```bash
for doc in .iap_kbm/postman-test-automation/runs/test-e2e/tasks/T0x/*.md .iap_kbm/postman-test-automation/runs/test-e2e/tasks/T0x/*.yaml
do
  python skills/postman-automation-orchestrator/scripts/validate.py "$doc" || exit 1
done
```

## Success Criteria

✅ All artifacts generated in correct locations per pathmap.json
✅ Full workflow cycle executes without errors
✅ All documents pass STD-OKF-001 validation
✅ Gates enforce HIL approval before task advance
✅ Test suite verifies end-to-end (test_orchestrator_e2e.py)

## Priority

1. **High:** Update T02-T06 routing (5 files, ~15 min each)
2. **High:** Test full cycle (requires manual workflow execution)
3. **Medium:** Add comprehensive e2e test suite
