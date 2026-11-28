# Changelog - ddd-domain-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: ddd-bounded-context-designer 0.3.0→0.4.0, ddd-context-map-designer 0.3.0→0.4.0, ddd-design-orchestrator 0.3.0→0.4.0, ddd-domain-contract-validator 0.3.0→0.4.0, ddd-domain-discovery 0.3.0→0.4.0, ddd-domain-event-designer 0.3.0→0.4.0, ddd-tactical-model-designer 0.3.0→0.4.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills con cambios, versión MINOR: ddd-bounded-context-designer, ddd-context-map-designer, ddd-design-orchestrator, ddd-domain-contract-validator, ddd-domain-discovery, ddd-domain-event-designer, ddd-tactical-model-designer.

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
