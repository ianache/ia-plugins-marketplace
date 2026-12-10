# Checklist G4

- [ ] Fuentes y provenance verificables
- [ ] Alcance y exclusiones explícitos
- [ ] Contenido sin invenciones; hechos separados de supuestos
- [ ] IDs y trazabilidad cruzada consistentes
- [ ] Cada BR declara `rule_type` (enum) y `evidence_level`; `scripts/rules.py check` sin errores
- [ ] Cada BR tiene ejemplo válido e inválido, o una pregunta abierta que lo justifique; ninguna sección dice solo «No registradas»
- [ ] La Trazabilidad no repite `related` ni `sources` (solo origen, evidencia de implementación y nivel de evidencia)
- [ ] Contradicciones, preguntas y owners registrados
- [ ] OKF v0.2 y STD-OKF-001 aplicados (`scripts/validate.py`)
- [ ] Evidencia del gate registrada (`templates/gate-evidence.json`)
- [ ] Aprobación humana identificada (no autoaprobación)

- Output routing: validar el contrato contra `assets/pathmap.md` y ejecutar `scripts/validate_pathmap.py`; tipo sin mapping o ruta divergente = BLOCKED.
