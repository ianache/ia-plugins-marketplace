# Mapa del primer lote

Leído de cada `workflow.py` y `assets/pathmap.json` del repositorio. Sin cambios de código.

| Plugin | Tareas (id, skill, gate) | Gates | Escenarios | Raíz de runs |
|---|---|---|---|---|
| postman-test-automation | T01 analyzer G1 · T02 collection-designer G2 · T03 test-data-manager G3 · T04 test-case-automator G4 · T05 automation-reviewer G5 · T06 newman-executor G6 | G0–G6 | greenfield, brownfield, evolution, regression (listas vacías en `SCENARIOS`) | `.iap_kbm/postman-test-automation/runs/` (vía `artifact_routing.run_control`) |
| infra-architecture-design | Dirigido por `resources/state-machine.yaml` y `resources/skill-registry.yaml`; no usa `SKILLS`/`GATES` | assessment G1 … handoff G5 (según plan del plugin) | greenfield, brownfield, evolution | `.iap_kbm/infra-architecture-design/runs/` |
| mobile-application-design | 6 skills: reconstruction, architecture, navigation-state, api-offline, evolution-release, handoff | G1–G6 | greenfield [1,2,3,5], brownfield [0,1,2,3,5], evolution [0..5] | `.iap_kbm/mobile-application-design/runs/` |
| ux-ui-design | flujos G1, pantallas G2, sistema atómico G3, prototipo G4, calidad G5, handoff G6 | G1–G6 | greenfield, brownfield, evolution | `.iap_kbm/ux-ui-design/runs/` |
| web-platform-design | T01 reconstruction G1 · T02 architecture G2 · T03 composition G3 · T04 integration G4 · T05 evolution G5 · T06 handoff G6 | G0–G6 | greenfield, brownfield, evolution (ver `SCENARIOS`) | `.iap_kbm/web-platform-design/runs/` (estado propio en `state.json`) |

## Runs existentes

- En el repositorio: **uno**, `.iap_kbm/postman-test-automation/runs/sesionusuario-brownfield-20261212` (formato legacy: `execution-plan.yaml`, `task-ledger.yaml`, `gate-register.yaml`, `run.yaml`).
- Ninguno para infra, mobile, ux-ui ni web en el repositorio. Esto no prueba que no existan en las máquinas de los usuarios, porque `.iap_kbm/` se crea en el proyecto de cada persona.
