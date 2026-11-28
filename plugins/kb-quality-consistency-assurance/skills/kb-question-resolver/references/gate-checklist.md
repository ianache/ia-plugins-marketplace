# Checklist del gate G5 para la fase 3 de kb-question-resolver

G5 (Change Impact) se evalúa solo después de que la fase 3 haya producido sus entradas. No es prerrequisito de las fases 1 y 2.

- [ ] `answer-hil.yaml` existe, tiene `decision` y `decided_by` no vacío.
- [ ] `dependency_map.yaml` corresponde al mismo `commit_sha` que `source_manifest.yaml`.
- [ ] Cada documento del delta tiene una fila en la tabla de impacto con su clasificación.
- [ ] Cada regla IMP-* se evaluó, o quedó registrada como `BLOCKED` con motivo.
- [ ] Todo hallazgo `confirmed` tiene `evidence` con ruta, SHA y excerpt.
- [ ] Ningún documento `stable` afectado figura como `ACTUALIZAR`.
- [ ] El veredicto global sigue las reglas de `impact-rules.md`.
- [ ] `answer-impact-gate.yaml` tiene `status` distinto de `passed` mientras falte HIL 2.
- [ ] El informe no contiene `approved: true`; esa marca la pone solo el humano.

## Resultado del gate

- `passed`: veredicto `READY_FOR_APPROVAL` y checklist completa. Solo habilita pedir HIL 2.
- `pending_approval`: veredicto `CONDITIONAL`, o `READY_FOR_APPROVAL` esperando HIL 2.
- `failed`: veredicto `NOT_READY` por `CONFLICTO`.
- `blocked`: falta una entrada o hay evidencia inaccesible; el veredicto es `UNCERTAIN`.
