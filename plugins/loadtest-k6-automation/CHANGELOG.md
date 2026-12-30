# Changelog - loadtest-k6-automation

Versionado con SemVer 2.0.0. La versión vigente está en `.claude-plugin/plugin.json`.

## [0.2.0] - 2026-12-29

### Añadido

- `assets/pathmap.json` (1.0.0) con la ruta del reporte `LOADTEST_REPORT` y su plantilla `templates/loadtest-automation-report.yaml`.

### Pendiente

- `LOADTEST_REPORT` no está en el catálogo STD-OKF-001: payload operativo, propuesta pendiente de HIL.

## [0.1.0] - 2026-12-29

### Añadido

- Plugin nuevo para pruebas de carga con Grafana k6. Incluye el skill `loadtest-automation` (0.4.0), copiado sin cambios desde `qa-design`.

### Pendiente

- `qa-design` conserva su copia de `loadtest-automation` hasta que se retire. Mientras tanto hay dos copias idénticas; hay que eliminar una al retirar `qa-design`.
