# Changelog - business-knowledge

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: biz-pack-validator-publisher 0.1.0→0.2.0, biz-context-objectives-analyst 0.1.0→0.2.0, biz-scenario-modeler 0.1.0→0.2.0, biz-rules-modeler 0.1.0→0.2.0, biz-knowledge-orchestrator 0.1.0→0.2.0, biz-stakeholder-capability-mapper 0.1.0→0.2.0, biz-information-model-designer 0.1.0→0.2.0, biz-glossary-curator 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
