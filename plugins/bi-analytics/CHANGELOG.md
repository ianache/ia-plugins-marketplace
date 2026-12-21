# Changelog - bi-analytics

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.4.3] - 2026-12-21

### Cambiado

- El `owner` de las plantillas y recursos OKF usa el id canónico de `plugins/owners-registry.yaml`. Skills: `bi-analytics-orchestrator` 0.3.1 → 0.3.2, `bi-dashboard-report-designer` 0.4.1 → 0.4.2, `bi-data-source-mapper` 0.4.1 → 0.4.2, `bi-decision-context-analyst` 0.4.1 → 0.4.2, `bi-dimensional-model-designer` 0.4.1 → 0.4.2, `bi-kpi-definition-designer` 0.4.1 → 0.4.2, `bi-quality-governance-validator` 0.4.1 → 0.4.2.

## [0.4.2] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido. Skills: `bi-analytics-orchestrator` 0.3.0 → 0.3.1, `bi-dashboard-report-designer` 0.4.0 → 0.4.1, `bi-data-source-mapper` 0.4.0 → 0.4.1, `bi-decision-context-analyst` 0.4.0 → 0.4.1, `bi-dimensional-model-designer` 0.4.0 → 0.4.1, `bi-kpi-definition-designer` 0.4.0 → 0.4.1, `bi-quality-governance-validator` 0.4.0 → 0.4.1.

## [0.4.1] - 2026-11-28

### Corregido

- README: el marketplace de instalación es `ia-plugins-marketplace` (antes `comsatel-skills-catalog`).

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: bi-analytics-orchestrator 0.2.0→0.3.0, bi-dashboard-report-designer 0.3.0→0.4.0, bi-data-source-mapper 0.3.0→0.4.0, bi-decision-context-analyst 0.3.0→0.4.0, bi-dimensional-model-designer 0.3.0→0.4.0, bi-kpi-definition-designer 0.3.0→0.4.0, bi-quality-governance-validator 0.3.0→0.4.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills con cambios, versión MINOR: bi-dashboard-report-designer, bi-data-source-mapper, bi-decision-context-analyst, bi-dimensional-model-designer, bi-kpi-definition-designer, bi-quality-governance-validator.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: bi-dimensional-model-designer 0.1.0→0.2.0, bi-dashboard-report-designer 0.1.0→0.2.0, bi-quality-governance-validator 0.1.0→0.2.0, bi-data-source-mapper 0.1.0→0.2.0, bi-analytics-orchestrator 0.1.0→0.2.0, bi-kpi-definition-designer 0.1.0→0.2.0, bi-decision-context-analyst 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
