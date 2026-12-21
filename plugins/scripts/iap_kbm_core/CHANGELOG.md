# Changelog - iap-kbm-core

Versioned with SemVer 2.0.0. La versión vigente está en `pyproject.toml` y `iap_kbm_core/__init__.py`. Cada versión se publica como release `core-v<versión>` (workflow `core-release.yml`, rama `core-release-candidate-<versión>`).

## [Unreleased]

## [0.4.0] - 2026-12-21

### Añadido

- `git_provenance(ws)`: `init` guarda `meta.git` en `run.yaml` y `approve-gate` guarda `git` en la decisión del gate (repositorio sin credenciales, rama, commit, cambios sin commit fuera de `.iap_kbm/` y ruta dentro del repositorio). Fuera de Git registra `available: false` con el motivo.

### Cambiado

- `run.yaml` guarda `workspace_root: "."` en lugar de la ruta absoluta, y las evidencias de `propose-gate` dentro del workspace se guardan relativas a él. Incompatible para quien leyera la ruta absoluta.
- Los workflows de los plugins fijan `_CORE_VERSION = '0.4.0'` (antes 0.3.4 o 0.2.0).
