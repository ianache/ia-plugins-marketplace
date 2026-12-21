# Changelog - uow-development-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.5.2] - 2026-12-21

### Cambiado

- El `owner` de las plantillas y recursos OKF usa el id canónico de `plugins/owners-registry.yaml`. Skills: `uow-agent-execution-planner` 0.5.1 → 0.5.2, `uow-codebase-mapper` 0.5.1 → 0.5.2, `uow-context-assembler` 0.5.1 → 0.5.2, `uow-contract-binder` 0.5.1 → 0.5.2, `uow-orchestrator` 0.5.1 → 0.5.2, `uow-readiness-reviewer` 0.5.1 → 0.5.2, `uow-slice-designer` 0.5.1 → 0.5.2.

## [0.5.1] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido. Skills: `uow-agent-execution-planner` 0.5.0 → 0.5.1, `uow-codebase-mapper` 0.5.0 → 0.5.1, `uow-context-assembler` 0.5.0 → 0.5.1, `uow-contract-binder` 0.5.0 → 0.5.1, `uow-orchestrator` 0.5.0 → 0.5.1, `uow-readiness-reviewer` 0.5.0 → 0.5.1, `uow-slice-designer` 0.5.0 → 0.5.1.

## [0.5.0] - 2026-12-08

### Añadido

- `uow-package.yaml` v2 (`manifest_version: 2`) con bloque `execution`: punto de entrada (UAP), perfil y plugins requeridos, repositorio (`source_commit`, `target_branch`), rutas permitidas y prohibidas, condiciones de parada, protocolo de desviaciones y criterios de terminado. Se deriva de UCM y UAP.
- `uow_package.py verify` comprueba además que `execution` coincide con los documentos.
- Pruebas `skills/uow-orchestrator/tests/test_uow_package.py`.

### Cambiado

- ROMPE_COMPATIBILIDAD: `verify` falla cerrado con manifiestos anteriores a v2; hay que regenerarlos con `build`.
- Versión MINOR por ser incompatible en plugin 0.y.z: plugin y todos los skills 0.4.0 → 0.5.0 (homogeneidad de versión del plugin).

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
