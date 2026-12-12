---
type: OKF-001
title: Test Data Architecture - SesionUsuario
version: 1.0.0
---

# Test Data Architecture

**API:** SesionUsuario v1.18.8  
**Microservice:** sesionusuario  
**Strategy:** UUID-per-run isolation  
**Cleanup:** External 3-phase idempotent

## Isolation Scheme
- test_run_id: UUID4 per execution
- Scope: 44 endpoints, 9 functional groups
- Lifetime: Duration of test execution

## PII Policy
- No real data
- Synthetic UUIDs for user_id
- Random integers for entity IDs

## Cleanup Responsibility
- Phase 1 (Immediate): 30s, delete by ID
- Phase 2 (Delayed): Daily, scan orphans
- Phase 3 (Recovery): 60s, interrupt recovery
