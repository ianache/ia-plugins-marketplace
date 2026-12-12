# Checklist G3

- [ ] Fuentes y provenance verificables
- [ ] Alcance y exclusiones explícitos
- [ ] Reglas y conclusiones sin invenciones
- [ ] IDs y trazabilidad cruzada consistentes
- [ ] ID de cada US = `RCP-NNN-US-NNN`, asignado con `us_ids.py next --rcp`, sin reutilizar y con `us_ids.py check` en 0 errores (también con `--git-ref` de ramas abiertas y `--also` de otras KB)
- [ ] IDs previos (`HU-NN-NN`, `US-001`) conservados en `legacy_id`
- [ ] Cada US cita su `IMD-NNN` en `related` y nombra sus objetos de negocio por concepto del IMD aprobado; sin conceptos inventados
- [ ] Cada US tiene la tabla de objetos de negocio con información de entrada y de salida por objeto (contenido, `Pregunta: PR-NN` o `No aplica` con motivo)
- [ ] Cada entrada y salida de la tabla cita al menos un criterio `CA-NN` de la historia
- [ ] Si hay épicas: ID `RCP-NNN-EPC-NNN`, cada `related` apunta a una US existente y ninguna US está en dos épicas
- [ ] Si hay épicas: criterio de agrupación explícito y cada criterio de la épica trazado a criterios de sus historias
- [ ] `scripts/validate_us_body.py --workspace <raíz>` en 0 errores: sin dependencias circulares, `related` con todas las dependencias, sin dependencias inexistentes, sin enlaces rotos, absolutos ni fuera de la KB, y todo documento OKF citado con enlace
- [ ] Avisos de `validate_us_body.py` revisados: cada ID sin documento y cada término ambiguo está registrado como pregunta abierta o resuelto
- [ ] Cada pregunta abierta tiene owner (o «por asignar») y dice qué criterio bloquea
- [ ] Contradicciones, preguntas y owners registrados
- [ ] OKF v0.2 y STD-OKF-001 aplicados
- [ ] Evidencia del gate registrada
- [ ] Aprobación humana identificada (no autoaprobación)

- Output routing: validar el contrato contra `assets/pathmap.md` y ejecutar `scripts/validate_pathmap.py`; tipo sin mapping o ruta divergente = BLOCKED.
