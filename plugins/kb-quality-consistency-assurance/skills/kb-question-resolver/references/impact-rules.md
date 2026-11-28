# Reglas de evaluación de impacto (fase 3)

Se aplican a cada documento que el delta de la respuesta HIL toca o que depende del concepto cambiado. Cada regla produce un hallazgo con su estado (`confirmed`, `suspected`, `unverified`) y su evidencia.

## Clasificación por documento

| Clasificación | Cuándo | Acción recomendada |
|---|---|---|
| `SIN_IMPACTO` | Ninguna regla dispara. | Ninguna. |
| `ACTUALIZAR` | Cambio mecánico y localizado: referencia, versión, entrada en `log.md`. | Incluir en el delta aprobado. |
| `REVISAR_HUMANO` | Hay hallazgos `suspected` o un documento `stable` afectado. | Revisión por persona antes de aplicar. |
| `CONFLICTO` | Contradicción con un hallazgo `confirmed`. | Decisión humana explícita; sin aplicación automática. |

## Reglas

| ID | Regla | Dispara cuando | Estado típico |
|---|---|---|---|
| IMP-PROP-001 | Propagación | Un documento referencia (`related_artifacts`, enlaces, índice) el concepto modificado. | `confirmed` si la referencia existe en el SHA |
| IMP-CONT-001 | Contradicción | Una afirmación existente y la respuesta propuesta son incompatibles. Se citan ambos pasajes. | `confirmed` si ambos pasajes están en el SHA; si no, `suspected` |
| IMP-DUP-001 | Duplicado | La respuesta ya existe, total o parcialmente, en otro documento. | `suspected` salvo coincidencia literal |
| IMP-STAT-001 | Estado | El documento afectado tiene `ciclo de vida: stable` o `verified`. | `confirmed` |
| IMP-STRU-001 | Estructura | El nuevo documento no tiene tipo aprobado, o falta frontmatter obligatorio. | `confirmed` |
| IMP-VER-001 | Versionado | El documento modificado no sube su versión SemVer. | `confirmed` |
| IMP-LOG-001 | Registro | El cambio no tiene entrada en `log.md`. | `confirmed` |
| IMP-PUB-001 | Publicación | Un índice, vista MCP/WebDAV o Context Pack depende del documento. | `suspected` hasta comprobar la generación |

## Veredicto global

- `NOT_READY`: hay al menos un `CONFLICTO`, o un hallazgo `confirmed` sin resolver.
- `UNCERTAIN`: falta evidencia para evaluar alguna regla. No se considera aprobable.
- `CONDITIONAL`: sin `CONFLICTO`, pero hay `REVISAR_HUMANO` o hallazgos `suspected` pendientes.
- `READY_FOR_APPROVAL`: todos los documentos son `SIN_IMPACTO` o `ACTUALIZAR`, sin hallazgos abiertos.

Ningún veredicto aplica cambios. Un veredicto `READY_FOR_APPROVAL` solo habilita la petición de HIL 2.

## Límites

- Un análisis por LLM no convierte una sospecha en bloqueo definitivo. Las contradicciones semánticas sin pasajes citados quedan en `suspected`.
- Las reglas de publicación no comprueban la generación real de índices; se declara `suspected` hasta que el orquestador aporte esa evidencia.
