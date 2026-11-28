# Changelog - uow-development-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: uow-agent-execution-planner 0.3.0→0.4.0, uow-codebase-mapper 0.3.0→0.4.0, uow-context-assembler 0.3.0→0.4.0, uow-contract-binder 0.3.0→0.4.0, uow-orchestrator 0.3.0→0.4.0, uow-readiness-reviewer 0.3.0→0.4.0, uow-slice-designer 0.3.0→0.4.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills versión MINOR para mantener la homogeneidad de versión con el plugin: todas las skills del plugin.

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
