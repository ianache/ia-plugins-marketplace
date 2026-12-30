# qa-test-plan-design

Planeamiento y diseño de pruebas por superficie y componente. Produce los casos de prueba (manuales o automatizables) con sus datos, y los entrega a los plugins de automatización: `postman-test-automation` (API) y `playwright-test-automation` (WEB).

- **Versión:** 0.2.0
- **Skills:** `qa-feature-analyzer`, `qa-test-design` y `qa-test-design-reviewer` (T01 a T03, copiados de `qa-design`), `test-plan_design-orchestrator` (0.1.0, orquestador T01-T04 con gates G1-G4 sobre `iap_kbm_core`) y `qa-test-data-designer` (0.1.0). Los skills de análisis, estrategia y revisión (T01 a T03 de `qa-design`) se migrarán aquí en una versión posterior.
- **Límite:** diseña los datos, no los materializa. Fixtures, seeds y TDA viven en los plugins de automatización.
