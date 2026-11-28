# Changelog - uow-development-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: uow-slice-designer 0.1.0→0.2.0, uow-orchestrator 0.1.0→0.2.0, uow-codebase-mapper 0.1.0→0.2.0, uow-contract-binder 0.1.0→0.2.0, uow-agent-execution-planner 0.1.0→0.2.0, uow-readiness-reviewer 0.1.0→0.2.0, uow-context-assembler 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
