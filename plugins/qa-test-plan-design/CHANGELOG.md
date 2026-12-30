# Changelog - qa-test-plan-design

Versionado con SemVer 2.0.0. La versión vigente está en `.claude-plugin/plugin.json`.

## [0.5.0] - 2026-12-29

### Añadido

- Skills de planeamiento de T01 a T03 de `qa-design`, copiados sin cambios: `qa-feature-analyzer`, `qa-test-design` y `qa-test-design-reviewer`. Los coordina `test-plan_design-orchestrator`.
- `qa-agentic-test-reviewer` (T06) no se mueve: su revisión se fusiona con los revisores de Playwright y Postman.

### Cambiado

- `qa-test-design`: la prueba del contrato cuenta 3 copias (las de este plugin), no 7.

### Pendiente

- `qa-design` sale de ambos catálogos y se mantiene en el repositorio. Sus copias de estos skills siguen allí hasta que se retire.
- Numeración: T04 de `qa-design` es la publicación de TC como issues (`publish_testcase_issues.py`), que no se ha movido. El T04 de este orquestador es la revisión de diseño.

## [0.4.0] - 2026-12-29

### Cambiado

- **Incompatible.** Las rutas de los entregables incluyen el SSP: `testing/<DSP-ID>/<SSP-ID>/`. Sin `--ssp-id`, el valor por defecto es `SSP-000`. `assets/pathmap.json` pasa a 2.0.0 y el orquestador a 0.2.0. Las pruebas de la versión 0.3.0 con rutas `testing/<DSP>/` ya no aplican.
- `init` acepta `--ssp-id` y `--ssp-path`. Un SSP distinto de `SSP-000` debe estar en `status: stable`.

## [0.3.0] - 2026-12-29

### Añadido

- `templates/` con una plantilla por tipo documental: QFA, QTS, TSN, TC, TDR, QTR y TEST_DATA_POOL.
- `assets/pathmap.json` (1.1.0) con el mapa `templates` y el estado frente a STD-OKF-001; `assets/pathmap.md` con las reglas.

### Pendiente

- `TEST_DATA_POOL` no está en el catálogo STD-OKF-001: propuesta pendiente de HIL.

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
