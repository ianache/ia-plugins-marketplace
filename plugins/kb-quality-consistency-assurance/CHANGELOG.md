# Changelog - kb-quality-consistency-assurance

Versioned with SemVer 2.0.0. Current version is in `.claude-plugin/plugin.json`.

## [0.2.0] - 2026-11-28

### Added

- Skill `kb-question-resolver` (0.1.0): responde preguntas del agente explorando la KB, propone respuestas candidatas y evalúa el impacto de la decisión HIL antes de aplicarla. Solo lectura; la aplicación queda en el orquestador tras aprobación humana.
- Modo `question-response` en `kb-quality-orchestrator` (0.1.0 → 0.2.0), con pausas HIL 1 y HIL 2 y G5 como gate de impacto.
- Pruebas de contrato `tests/test_kb_question_resolver.py`.

### Changed

- `tests/test_mod_patterns.py`: el conteo de skills pasa de 7 a 8.

## [0.1.0] - 2026-11-22

### Established

- Started the plugin and skill history at baseline 0.1.0.
- Aligned the plugin with the current STD-OKF-001 baseline and both plugin marketplaces.
