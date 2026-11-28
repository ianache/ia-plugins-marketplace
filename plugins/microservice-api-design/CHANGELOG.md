# Changelog - microservice-api-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.3.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: api-integration-contract-designer 0.2.0→0.3.0, microservice-boundary-architecture-designer 0.2.0→0.3.0, microservice-codebase-handoff 0.2.0→0.3.0, microservice-design-orchestrator 0.2.0→0.3.0, microservice-evolution-planner 0.2.0→0.3.0, microservice-functionality-designer 0.2.0→0.3.0, microservice-reconstruction-analyzer 0.2.0→0.3.0.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: microservice-design-orchestrator 0.1.0→0.2.0, microservice-boundary-architecture-designer 0.1.0→0.2.0, microservice-reconstruction-analyzer 0.1.0→0.2.0, microservice-evolution-planner 0.1.0→0.2.0, api-integration-contract-designer 0.1.0→0.2.0, microservice-functionality-designer 0.1.0→0.2.0, microservice-codebase-handoff 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
