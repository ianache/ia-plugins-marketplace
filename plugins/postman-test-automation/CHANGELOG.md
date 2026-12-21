# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.0] - 2026-12-21

### Cambiado

- `run_core.py`: `run.yaml` guarda `workspace_root: "."` (la carpeta que contiene `.iap_kbm/`) en lugar de la ruta absoluta de la máquina, y las evidencias de `propose-gate` que están dentro del workspace se guardan relativas a él. Los runs existentes no cambian. Incompatible para quien leyera la ruta absoluta de `run.yaml`.

## [0.4.2] - 2026-12-21

### Cambiado

- El `owner` de las plantillas y recursos OKF usa el id canónico de `plugins/owners-registry.yaml`.

## [0.4.1] - 2026-12-21

### Corregido

- Copia de STD-OKF-001 v0.4.0-stable resincronizada con el maestro: el frontmatter declaraba `version: "0.1.0"` y ahora declara `"0.4.0"`. Sin cambios de contenido.

## [0.4.0] - 2026-12-21

### Añadido

- `run_core.py`: `init` registra en `run.yaml` (`meta.git`) el repositorio (sin credenciales), la rama, el commit y si hay cambios sin commit; `approve-gate` guarda lo mismo en la decisión del gate (`decision.git`). Fuera de un repositorio Git se registra `available: false` con el motivo, sin fallar.

## [0.3.0] - 2026-12-12

### Corregido

- Manifiesto de Codex igualado a la versión del plugin (0.3.0).

### Añadido

- **Mejora de artefactos del orchestrator:** Nuevos documentos de referencia para garantizar alineación a STD-RUN-001 y STD-OKF-001:
  - `references/workflow-contract.md`: Contrato de skills especializados (T01–T06), gate control, handoff interoperable.
  - `references/gate-checklist.md`: Criterios detallados de aprobación por gate (G0–G6), checks de propuesta, decisiones HIL.
  - `scripts/validate.py`: Validador de documentos OKF para orchestrator.

### Cambiado

- **SKILL.md del orchestrador:** Restructurado con secciones más detalladas: Objetivo, Activación y Escenarios, Ejecución, Protocolo Epistémico, Gates (tabla), Documentos y Gobierno, Recursos. Versión bump: 0.2.0 → 0.3.0.
- **Outputs:** Aclaración explícita de que genera artefactos operativos (run.yaml, plan.yaml, ledger.yaml, gates.yaml) y documentos OKF en `testing/<microservice>/` según `pathmap.json`.

### Corregido

- Documentación de outputs en SKILL.md frontmatter ahora refleja correctamente los 4 artefactos STD-RUN-001 + documentos OKF.

## [0.2.0] - 2026-12-12

### Cambiado

- **Integración con qa-design:** el orquestador declara los artefactos que requiere (TC aprobados, `test-data-manifest.yaml`, TDA-OKF) y deja `qa-request.yaml` si faltan. Skill `postman-automation-orchestrator` 0.2.0.
- **Documento de datos renombrado:** el documento de arquitectura de datos pasa de tipo `TDA` a `PTA`, para no chocar con el `TDA` (Test Data Asset) de qa-design. Skill `postman-test-data-manager` 0.2.0.
- Skill `postman-test-case-automator` 0.2.0: entradas `TDA-OKF (qa-design)` y `PTA`.
- Convención de carpetas `RF##-<funcionalidad>` / `<ID> - <Nombre>` y validador `validar_coleccion.py` incorporados desde el skill retirado de qa-design. Skill `postman-collection-designer` 0.2.0.

[Sin publicar]

---

## [0.1.0] — 2026-12-11

### Added

- **Plugin scaffold:** Estructura base `plugins/postman-test-automation/` con manifiestos `.claude-plugin` y `.codex-plugin`, documentación (README, DOCUMENTACION, OUTPUT-PATH-POLICY, VALIDATION), pathmap (JSON y Markdown).
- **Orquestador (T0):** `postman-automation-orchestrator` skill (v0.1.0) con:
  - Contratos de entrada/salida (JSON schema)
  - DAG sin ciclos (G0 → T01 → G1 → T02 ⥂ T03 → T04 → T05 → T06 → G6)
  - Gate register con HIL enforcement (decision_ref requerido para aprobación)
  - Plantillas: execution-plan.yaml, task-ledger.yaml, gate-register.yaml
- **Task 01 (T01):** `postman-context-impact-analyzer` skill (v0.1.0) con:
  - Análisis de FDT, OpenAPI, QTD, TC
  - Inventario de funcionalidades e impacto (CREATE/UPDATE/NO_CHANGE/RETIRE)
  - Detección de huérfanos y conflictos
  - Gate G1 (Context & Impact Ready)
- **Task 02 (T02):** `postman-collection-designer` skill (v0.1.0) con:
  - Diseño de estructura FCTM (Funcionalidades → Carpetas → TC → Fases)
  - Mapeo de TC a endpoint principal
  - Detección de colisiones de nombres
  - Gate G2 (Collection Design Ready)
- **Estándar OKF-001:** Copia de `standards/STD-OKF-001-v0.4.0-stable.md` (read-only).
- **Tests de integración MVP 1:**
  - `test_plugin_structure.py`: Validación de estructura de directorios y archivos
  - `test_oaf_compliance.py`: Cumplimiento de OKF-001 (frontmatter, schemas)
  - `test_pathmap_coverage.py`: Consistencia de pathmap.json
  - `test_greenfield_simple.py`: Flujo greenfield end-to-end (orquestador → T01 → T02 → gates)
- **Marketplace registration:** Entrada en `.claude-plugin/marketplace.json` y `.codex-plugin/marketplace.json`.

### Planned

- **MVP 2 (Test Automation):** Task 03–05 (datos, fases, revisión independiente), Assertions con oráculos preservados.
- **MVP 3 (Execution Engineering):** Task 06 (Newman), GitLab CI/CD, Allure, Metrics, recuperación.
- **MVP 4 (Marketplace Integration):** Compatibilidad y paridad con `qa-design/skills/postman-automation`, retiro gobernado.

---

**Línea base:** 0.1.0 (2026-11-22 reset según AGENTS.md)
