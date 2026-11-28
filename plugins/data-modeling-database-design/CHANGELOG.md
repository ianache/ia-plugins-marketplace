# Changelog - data-modeling-database-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.3.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: dm-data-boundary-designer 0.2.0→0.3.0, dm-data-design-validator 0.2.0→0.3.0, dm-database-migration-designer 0.2.0→0.3.0, dm-design-orchestrator 0.2.0→0.3.0, dm-logical-model-designer 0.2.0→0.3.0, dm-physical-model-designer 0.2.0→0.3.0, dm-schema-reconstruction-analyzer 0.2.0→0.3.0.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: dm-data-design-validator 0.1.0→0.2.0, dm-schema-reconstruction-analyzer 0.1.0→0.2.0, dm-data-boundary-designer 0.1.0→0.2.0, dm-logical-model-designer 0.1.0→0.2.0, dm-design-orchestrator 0.1.0→0.2.0, dm-physical-model-designer 0.1.0→0.2.0, dm-database-migration-designer 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
