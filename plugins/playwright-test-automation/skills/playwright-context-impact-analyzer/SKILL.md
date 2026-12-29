---
name: playwright-context-impact-analyzer
description: Use when analizar TC/ATC del SSP-xxx del sprint para inferir o confirmar el AUT, riesgos y superficie de prueba de una automatización Playwright (QFA).
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  task: T01
  gate: G1
---

# Playwright Context Impact Analyzer

Analiza los casos de prueba (TC/ATC) del alcance del sprint y propone el AUT y la superficie a automatizar. Produce el documento QFA (QA Feature Analysis Pack).

## Entrada (contrato)

- `aut` (confirmado o inferido), `component`, `sprint_ssp` del run.
- TC/ATC del SSP-xxx o de la KB, con identificador.
- Opcional: DSP y mapa de rutas o componentes del AUT en el repositorio.

## Salida (contrato)

- `codebase/<aut>/e2e/docs/QFA.md` (tipo QFA): TC/ATC trazados, superficies (rutas, componentes), riesgos, ambigüedades, supuestos aislados. Matriz de cobertura inicial TC → superficie.

## Reglas

- Todo fichero producido vive bajo `codebase/<aut>/` (`e2e/` para pruebas). Nunca fuera del componente web del AUT.
- Documentos OKF con frontmatter STD-OKF-001 v0.4.0-stable: `type`, `id`, `title`, `description`, `version`, `status: draft`, `owner`, `classification`, `tags`, `generated`, `sources`.
- Supuestos sin evidencia van a `## Supuestos y Brechas Pendientes de Evidencia` con `x-condition: has-assumptions`. Nada de `TBD` ni secciones vacías: se devuelven preguntas bloqueantes.
- Un resultado `READY` no aprueba el gate: lo aprueba solo un humano.
