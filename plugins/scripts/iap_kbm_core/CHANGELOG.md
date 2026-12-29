# Changelog - iap-kbm-core

Versioned with SemVer 2.0.0. La versión vigente está en `pyproject.toml` y `iap_kbm_core/__init__.py`. Cada versión se publica como release `core-v<versión>` (workflow `core-release.yml`, rama `core-release-candidate-<versión>`).

## [Unreleased]

## [0.5.0] - 2026-12-21

### Añadido

- Módulo `iap_kbm_core.kq` (STD-KQ-001 v0.1.0): `new` crea un registro KQ leyendo el frontmatter de cada documento en su commit, enruta por `owner` con `plugins/owners-registry.yaml` (alias y `steward` de `catalog/kq-routing.yaml`), calcula la vigencia y guarda `origin_task.git` con `git_provenance()`; `check` aplica el esquema y las reglas KQ-V01…V09; `close-check` verifica el cierre (merge alcanzable desde `main` y documentos `stable` en la versión declarada); `to-question` proyecta a `question.yaml` y `source_manifest.yaml` de `kb-question-resolver`; `issue` imprime título, etiquetas y cuerpo del adaptador `issue`. No llama a APIs de GitLab ni GitHub.
- `kq_schema.json` empaquetado; es copia exacta de `plugins/kq/kq-v1.schema.json` (lo verifica `tests/test_kq.py`).

### Cambiado

- Los workflows de los plugins fijan `_CORE_VERSION = '0.5.0'`. `core-release.yml` publica desde la rama `core-release-candidate-0.5.0`.

## [0.4.0] - 2026-12-21

### Añadido

- `git_provenance(ws)`: `init` guarda `meta.git` en `run.yaml` y `approve-gate` guarda `git` en la decisión del gate (repositorio sin credenciales, rama, commit, cambios sin commit fuera de `.iap_kbm/` y ruta dentro del repositorio). Fuera de Git registra `available: false` con el motivo.

### Cambiado

- `run.yaml` guarda `workspace_root: "."` en lugar de la ruta absoluta, y las evidencias de `propose-gate` dentro del workspace se guardan relativas a él. Incompatible para quien leyera la ruta absoluta.
- Los workflows de los plugins fijan `_CORE_VERSION = '0.4.0'` (antes 0.3.4 o 0.2.0).
