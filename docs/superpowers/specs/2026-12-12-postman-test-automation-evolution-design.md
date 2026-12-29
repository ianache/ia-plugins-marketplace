# Postman Test Automation Plugin Evolution — Design

**Goal:** Evolve postman-test-automation so the 6 task skills (T01-T06) execute real code that produces OKF documents during workflow runs, with Postman.json environment-parameterized and routed to declared paths.

## Approach: All 6 Skills with Unified Execution Pattern

Implement all T01-T06 skills in parallel, each following the same execution interface:
- Real skill code (not standalone generators) invoked by orchestrator DAG
- Each skill receives `run_id`, `microservice`, `environment` as inputs
- Each skill produces OKF-compliant Markdown document to `testing/<microservice>/<type>/`
- T04 & T06 also produce Postman.json to `codebase/<microservice>/tests/functional/`
- Full DAG execution cycles verified with documents at correct paths

## Why This Approach

**Single pattern across all 6:** Easier to validate end-to-end, easier to replicate. Each skill follows the same contract: input → real execution → OKF document at declared path.

**Environment parameterization:** Postman.json includes base URL, credentials, and other env-specific config (qa.comsatel.com.pe vs pre.comsatel.com.pe, client_credentials, etc.) passed via `environment` parameter.

**Verification:** Full workflow cycle proves orchestrator → run_core → pathmap routing → document placement works for all skills simultaneously.

## Scope

**Skill implementation (T01-T06):**
- T01 (context-impact-analyzer): TC-ANALYSIS to `testing/<microservice>/context/`
- T02 (collection-designer): COLLECTION-DESIGN to `testing/<microservice>/collection/`
- T03 (test-data-manager): TEST-DATA-PLAN to `testing/<microservice>/data/`
- T04 (test-case-automator): TC-MAPPING to `testing/<microservice>/mapping/` + Postman.json
- T05 (automation-reviewer): AUTOMATION-REVIEW to `testing/<microservice>/review/`
- T06 (newman-executor): NEWMAN-RESULTS to `testing/<microservice>/results/` + Postman.json

**Validation:**
- Run full workflow cycle; verify all 6 documents produced at declared paths
- Validate run-plan Mod alignment (actual code, not template)
- Verify architecture-design pathmap pattern match

## Constraints

- Postman.json structure must support environment variables (base URL, credentials per environment)
- OKF documents must have required frontmatter (type, status, metadata with run_id, microservice, skill, version)
- Skills execute via orchestrator DAG defined in `workflow.py`, coordinated by `run_core.py`
- All document production during run, not before/after

## Not in Scope

- Newman execution (T06 produces NEWMAN-RESULTS document, actual test runs are separate)
- UI for environment configuration (passed as parameters)
- Backward compatibility with pre-DAG skill execution

---

**Next step:** Approve this design, then invoke writing-plans to create detailed implementation plan.
