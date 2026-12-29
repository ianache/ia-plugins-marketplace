# Changelog - qa-test-plan-design

Versionado con SemVer 2.0.0. La versión vigente está en `.claude-plugin/plugin.json`.

## [0.2.0] - 2026-12-29

### Añadido

- Skill `test-plan_design-orchestrator` (0.1.0): orquestador del planeamiento y diseño de pruebas sobre un DSP, con T01 a T04 y gates G1 a G4 sobre `iap_kbm_core` (STD-RUN-001). `init` solo acepta un DSP en `status: stable`; un DSP ausente o en otro estado se rechaza antes de crear el run.
- `assets/pathmap.json` (1.0.0): rutas de los entregables bajo `testing/<DSP-ID>/`.

### Pendiente

- T01 a T03 dependen de skills que aún viven en `qa-design`; hasta migrarlos, el plan puede iniciarse pero no completarse.
- El core crea la carpeta del run antes de validar `init_meta`. El plugin valida el DSP antes de llamar al core; el problema de fondo queda en `iap_kbm_core`, sin cambiar (requiere aprobación).

## [0.1.0] - 2026-12-29

### Añadido

- Plugin nuevo, planeamiento y diseño de pruebas. Primer skill: `qa-test-data-designer` (0.1.0).
