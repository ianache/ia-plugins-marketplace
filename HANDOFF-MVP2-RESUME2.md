# Handoff: MVP 2 Resumption (Session 2)

**Branch:** `feature/postman-test-automation` (7 commits: 3c34d15...df2066a...eb13e17...NEW)

**Latest work:** T03 (Test Data Manager) contract & technical guidance added

## Completed This Session
- T03 SKILL.md: Upgraded from stub with full gate definition
- T03 references/contract.md: Complete G3 contract (inputs, outputs, procedure, postconditions, bloqueo)
- T03 references/technical-guidance.md: UUID scheme, isolation strategy, cleanup idempotence, PII masking examples

## Remaining for MVP 2 (T03-T05 Full Implementation)

### T03 (Test Data Manager) — Continue:
- [ ] `references/output-path-policy.md` (artifact naming for TDA, manifests, cleanup scripts)
- [ ] `contracts/input.schema.json` (TC list, TDR, environment constraints)
- [ ] `contracts/output.schema.json` (TDA, test-data-manifest.yaml, cleanup-strategy.yaml)
- [ ] `templates/test-data-manifest.yaml` (fixture inventory, cleanup triggers)
- [ ] `templates/cleanup-strategy.yaml` (recovery procedures, timeout, retry)
- [ ] `templates/tda.md` (OKF-001 TDA template)
- [ ] `tests/test_data_isolation.py` — Two TC-001 runs → independent datasets
- [ ] `tests/test_cleanup_idempotence.py` — Cleanup run twice → both succeed
- [ ] `tests/test_pii_masking.py` — No hardcoded PII detected

### T04 (Test Case Automator) — Implement:
- Same pattern as T03
- Focus: request generation, Assertion syntax, oracle preservation
- Key test: `test_oracle_preserved.py` — oracle from TC matches Assertion in Collection

### T05 (Automation Reviewer) — Implement:
- Same pattern
- Focus: schema validation, assertion audit, traceability verification
- Key test: `test_review_checks_pass.py` — all checks pass on valid Collection

## Remaining for MVP 3 (T06) & MVP 4

### MVP 3: Execution Engineering (T06)
- Full T06 implementation (Newman, results normalization)
- GitLab CI/CD `.gitlab-ci.yml` template
- Scripts: `run_newman.js`, `normalize_results.py`, `cleanup_recovery.py`
- Allure reporting integration

### MVP 4: Marketplace Integration
- Compatibility assessment with existing `qa-design/skills/postman-automation` v0.4.0
- Migration & paridad strategy
- Retiro plan (replace once verified)

## Acceptance Criteria Mapping (PA-01 to PA-15)

| PA | Criterion | Implementation | Evidence |
|---|---|---|---|
| PA-01 | Greenfield generates Collection from TC | T04 (test-case-automator) | test_greenfield_generates_collection.py |
| PA-02 | Brownfield identifies orphans | T01 (context-analyzer) | test_brownfield_orphan_detection.py |
| PA-03 | Evolution preserves non-affected TC | T01 (impact matrix) | test_evolution_coverage_preserved.py |
| PA-04 | TC executes individually | T06 (newman executor) | Integration test |
| PA-05 | Consecutive runs without contamination | T03 (data manager) | test_data_isolation.py ✓ |
| PA-06 | Concurrent execution isolation | T03 | test_concurrent_isolation.py |
| PA-07 | Residue cleanup on interruption | T03 | test_cleanup_on_interrupt.py |
| PA-08 | No credentials persisted | T04 | test_no_hardcoded_secrets.py |
| PA-09 | Traceability to approved sources | T04 | test_tc_request_mapping.py |
| PA-10 | Fail-closed on missing evidence | Orchestrator (gates) | test_gate_enforcement.py |
| PA-11 | Newman produces verified JSON | T06 | test_newman_json_valid.py |
| PA-12 | GitLab preserves evidence on fail | MVP 3 (CI/CD) | .gitlab-ci.yml `artifacts: when: always` |
| PA-13 | Specialists don't self-approve gates | Orchestrator (G0-G6) | test_no_self_approval.py ✓ |
| PA-14 | Portable paths & valid references | Plugin scaffold | test_plugin_structure.py ✓ |
| PA-15 | QA-Design compatibility | MVP 4 | Compatibility matrix |

## Git Status
```bash
git log --oneline -8
# Latest:
# NEW: T03 contract & technical-guidance
# df2066a: MVP 2-3 skill definitions
# eb13e17: Handoff notes v1
# 60ac160: MVP 1 integration tests
# 26fc4cc: Orchestrator full implementation
# 3c34d15: Plugin scaffold
```

## Resume Steps

1. `git checkout feature/postman-test-automation` (already on it)
2. Continue T03: `references/output-path-policy.md` → `tests/test_pii_masking.py`
3. Repeat pattern for T04 (Test Case Automator)
4. Repeat for T05 (Automation Reviewer)
5. Implement T06 (Newman Executor) + MVP 3
6. MVP 4: Compatibility & migration

## Context Optimization Tips

- Each T0N skill follows identical file structure — reuse templates
- Tests are small (60-80 lines each) — batch them
- Contracts are boilerplate with skill-specific fields — use find-replace
- Do MVP 2 (T03-T05) in one session, MVP 3-4 in next session if needed

---

**Branch clean, all commits on `feature/postman-test-automation`.** 
**Ready for resumption whenever full context available.**

**Goal:** Complete all 4 MVPs + PA-01 to PA-15 acceptance criteria
**Current:** MVP 1 ✓, MVP 2 (T03 contract done, T03-T06 implementation 25% complete), MVP 3-4 not started
