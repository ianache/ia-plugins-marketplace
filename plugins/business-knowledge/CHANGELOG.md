# Changelog - business-knowledge

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: biz-context-objectives-analyst 0.3.0→0.4.0, biz-glossary-curator 0.3.0→0.4.0, biz-information-model-designer 0.3.0→0.4.0, biz-knowledge-orchestrator 0.2.0→0.3.0, biz-pack-validator-publisher 0.3.0→0.4.0, biz-rules-modeler 0.3.0→0.4.0, biz-scenario-modeler 0.3.0→0.4.0, biz-stakeholder-capability-mapper 0.3.0→0.4.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills con cambios, versión MINOR: biz-context-objectives-analyst, biz-glossary-curator, biz-information-model-designer, biz-pack-validator-publisher, biz-rules-modeler, biz-scenario-modeler, biz-stakeholder-capability-mapper.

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
