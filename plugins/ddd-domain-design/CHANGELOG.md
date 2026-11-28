# Changelog - ddd-domain-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: ddd-domain-discovery 0.1.0→0.2.0, ddd-domain-contract-validator 0.1.0→0.2.0, ddd-domain-event-designer 0.1.0→0.2.0, ddd-tactical-model-designer 0.1.0→0.2.0, ddd-bounded-context-designer 0.1.0→0.2.0, ddd-design-orchestrator 0.1.0→0.2.0, ddd-context-map-designer 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
