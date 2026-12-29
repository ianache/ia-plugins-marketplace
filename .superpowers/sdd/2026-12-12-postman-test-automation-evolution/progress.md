# SDD ledger — plan: docs/superpowers/plans/2026-12-12-postman-test-automation-evolution.md

## Pre-flight

**Spec:** docs/superpowers/specs/2026-12-12-postman-test-automation-evolution-design.md

**Global Constraints:**
- Postman.json structure must support environment variables (base URL, credentials per environment)
- OKF documents must have required frontmatter (type, status, metadata with run_id, microservice, skill, version, created_at)
- Skills execute via orchestrator DAG, coordinated by run_core.py
- Document production during run, not before/after
- TDD: every step watches test fail first

**Task Interfaces Pre-flight Check:**
- T01 → T02 → T03 → T04 → T05 → T06: All independent, no consuming/producing dependencies
- Pre-flight: no shared interfaces
- Integration test (Task 7) consumes all 6 executors

---

