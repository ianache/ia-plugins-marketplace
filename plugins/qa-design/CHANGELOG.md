# Changelog - qa-design

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [2.1.0] - 2026-12-21

### Añadido

- `qa-test-design` emite un registro KQ (STD-KQ-001) por cada AMB-* con `python -m iap_kbm_core.kq new` (requiere `iap-kbm-core` 0.5.0); el TC `BLOCKED_CLARIFICATION` enlaza su consulta con `kq_ref` en `coverage-matrix.yaml`.
- `check_test_design.py` (copias de `qa-test-design` y `qa-test-design-reviewer`) devuelve `warnings` con los TC bloqueados sin `kq_ref` válido. Es un aviso: no cambia los checks ni el resultado del gate. Skills: `qa-test-design` 0.4.2 → 0.5.0, `qa-test-design-reviewer` 0.4.2 → 0.5.0.

## [2.0.2] - 2026-12-21

### Cambiado

- El `owner` de las plantillas y recursos OKF usa el id canónico de `plugins/owners-registry.yaml`. Skills: `qa-agentic-test-engineer` 0.4.2 → 0.4.3, `qa-agentic-test-reviewer` 0.4.1 → 0.4.2, `qa-feature-analyzer` 0.4.1 → 0.4.2, `qa-quality-intelligence` 0.4.1 → 0.4.2, `qa-sdlc-orchestrator` 0.6.1 → 0.6.2, `qa-test-design` 0.4.1 → 0.4.2, `qa-test-design-reviewer` 0.4.1 → 0.4.2.

## [2.0.1] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido. Skills: `qa-agentic-test-engineer` 0.4.1 → 0.4.2, `qa-agentic-test-reviewer` 0.4.0 → 0.4.1, `qa-feature-analyzer` 0.4.0 → 0.4.1, `qa-quality-intelligence` 0.4.0 → 0.4.1, `qa-sdlc-orchestrator` 0.6.0 → 0.6.1, `qa-test-design` 0.4.0 → 0.4.1, `qa-test-design-reviewer` 0.4.0 → 0.4.1.

## [2.0.0] - 2026-12-12

### Corregido

- Manifiesto de Codex igualado a la versión del plugin (2.0.0).

### Cambiado

- **Incompatible:** se elimina el skill `postman-automation`. El subordinado `SUB-<ms>-FUN` lo implementa ahora el plugin `postman-test-automation` (skill `postman-automation-orchestrator`).
- `qa-sdlc-orchestrator` 0.6.0: activa el plugin de Postman; antes de `SUB-<ms>-FUN` exige los artefactos requeridos (TC aprobados, `test-data-manifest.yaml`, TDA-OKF) y atiende `qa-request.yaml`. Se corrige la versión registrada, que estaba en 0.5.0 sin entrada.
- `qa-agentic-test-engineer` 0.4.1: texto de delegación actualizado al plugin de Postman. El reporte `postman-automation-report.yaml` se mantiene como ruta compatible.

## [1.0.0] - 2026-12-10

### Cambiado

- **qa-sdlc-orchestrator**: realineamiento estructural con modelo de `requirements-engineering-orchestrator`. Reorganizada documentación en secciones temáticas: Activación, Responsabilidad, Flujo base, Entidades canónicas, Coordinación dinámica, Alcance DSP/SSP, Control del run, Política de gates, Restricciones operativas, Protocolo Epistémico, Requerimientos, Plantillas y CA-04.2. Skill versión: 0.5.0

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
