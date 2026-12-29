# Changelog

Formato [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versionado [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido

- Aplicación de prueba `demo-web` (fuera del paquete del plugin, en `testing/playwright-test-automation/aut-demo/`) con un spec de login.
- Prueba de ciclo real G0 → T06 con ejecución de Playwright y evidencia con `sha256`, y prueba de detección de evidencia alterada en `check`.
- Prueba de compatibilidad con el visor de runs (sin cambios en `plugins/scripts`).

## [0.1.0] - 2026-12-29

### Añadido

- Plugin `playwright-test-automation`: automatización funcional con Playwright.
- Orquestador `playwright-test-automation-orchestrator` con tareas T01-T06 y gates G0-G6 sobre `iap_kbm_core` (STD-RUN-001).
- Skills T01 `playwright-context-impact-analyzer` (QFA), T02 `playwright-automation-designer` (QTE), T03 `playwright-test-data-manager` (TDR/TDA), T04 `playwright-test-case-automator` (AT), T05 `playwright-automation-reviewer` (QER), T06 `playwright-test-executor` (EXEC/EVD).
- Ubicación obligatoria de automatizaciones y documentos bajo `codebase/<aut>/` (invariante en `check`).
- Copia de STD-OKF-001 v0.4.0-stable idéntica al maestro.
