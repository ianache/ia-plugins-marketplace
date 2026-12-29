# Changelog - infra-architecture-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.3.1] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.3.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: infrastructure-architecture-design 0.2.0→0.3.0, infrastructure-assessment 0.2.0→0.3.0, infrastructure-delivery-design 0.2.0→0.3.0, infrastructure-governance-handoff 0.2.0→0.3.0, infrastructure-operations-design 0.2.0→0.3.0, infrastructure-orchestrator 0.2.0→0.3.0, infrastructure-security-design 0.2.0→0.3.0.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: infrastructure-operations-design 0.1.0→0.2.0, infrastructure-architecture-design 0.1.0→0.2.0, infrastructure-security-design 0.1.0→0.2.0, infrastructure-orchestrator 0.1.0→0.2.0, infrastructure-governance-handoff 0.1.0→0.2.0, infrastructure-assessment 0.1.0→0.2.0, infrastructure-delivery-design 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
