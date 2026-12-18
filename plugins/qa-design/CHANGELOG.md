# Changelog - qa-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [Unreleased]

### Cambiado

- `postman-automation` 0.5.0: la colección se escribe en `codebase/<microservicio>/test/functional/Postman.json` (P mayúscula), dentro de la raíz de la knowledge base, donde `codebase/` guarda las fuentes de cada componente. Si el archivo existe se actualizan los casos de prueba: TC existentes `UPDATE`/`NO_CHANGE`, TC nuevos `CREATE`, carpetas sin TC `HUERFANO` (no se borran). Si `codebase/<microservicio>/` no existe, busca el catálogo de componentes en toda la KB y clona la rama indicada; si no lo encuentra, pide al humano (HIL) la URL del repositorio y la rama (`BLOCKED_CLARIFICATION` hasta recibirlas).
- `qa-agentic-test-engineer` y `docs/DISENO-separacion-actividades-qa.md` apuntan a la nueva ruta.

## [0.4.0] - 2026-11-28

### Cambiado

- Estándar propagado: STD-OKF-001 v0.4.0-stable (maestro y copias sincronizados).
- Instrucciones de skills: `stable` lo asigna solo la aprobación humana del gate, no la skill.
- Skills con cambios, versión MINOR: loadtest-automation 0.2.0→0.4.0, postman-automation 0.2.0→0.4.0, qa-agentic-test-engineer 0.3.0→0.4.0, qa-agentic-test-reviewer 0.3.0→0.4.0, qa-feature-analyzer 0.3.0→0.4.0, qa-quality-intelligence 0.3.0→0.4.0, qa-sdlc-orchestrator 0.3.0→0.4.0, qa-test-design 0.3.0→0.4.0, qa-test-design-reviewer 0.3.0→0.4.0, web-automation 0.2.0→0.4.0.

## [0.3.0] - 2026-11-28

### Cambiado
- `status` solo como campo del frontmatter OKF; asignaciones de `status` en el cuerpo Markdown sustituidas: ciclo de vida en prosa y ejemplos, `condition` para estados operativos.
- Skills versión MINOR para mantener la homogeneidad de versión con el plugin: todas las skills del plugin.

## [0.2.0] - 2026-11-28

### Cambiado

- Rutas de salida de ejecución: `.comsatel/` → `.iap_kbm/` (cambio incompatible, ROMPE_COMPATIBILIDAD).
- Estándar propagado: STD-OKF-001 v0.2.0-stable (maestro y copias sincronizados; referencias de versión actualizadas).
- Skills con cambios, versión MINOR: qa-agentic-test-engineer 0.1.0→0.2.0, qa-test-design 0.1.0→0.2.0, qa-sdlc-orchestrator 0.1.0→0.2.0, qa-test-design-reviewer 0.1.0→0.2.0, qa-quality-intelligence 0.1.0→0.2.0, qa-feature-analyzer 0.1.0→0.2.0, qa-agentic-test-reviewer 0.1.0→0.2.0.

### Notas

- Los runs existentes en `.comsatel/` no se migran automáticamente.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
