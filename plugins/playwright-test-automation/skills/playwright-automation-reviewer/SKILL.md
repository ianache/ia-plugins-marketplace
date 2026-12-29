---
name: playwright-automation-reviewer
description: Use when revisar la automatización Playwright de un AUT frente a sus TC, su estructura, estabilidad y datos (QER).
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  task: T05
  gate: G5
---

# Playwright Automation Reviewer

Revisa de forma independiente la implementación frente a los TC aprobados: trazabilidad AT-TC, selectores frágiles, esperas, aislamiento, datos y ubicación.

## Entrada (contrato)

- Código y AT de T04 bajo `codebase/<aut>/e2e/`.
- QTE, TDR/TDA y TC/ATC aprobados.

## Salida (contrato)

- `codebase/<aut>/e2e/docs/QER.md` (tipo QER): hallazgos con severidad, acciones correctivas y revisión humana requerida; trazabilidad AT-TC.

## Reglas

- Todo fichero producido vive bajo `codebase/<aut>/` (`e2e/` para pruebas). Nunca fuera del componente web del AUT.
- Documentos OKF con frontmatter STD-OKF-001 v0.4.0-stable: `type`, `id`, `title`, `description`, `version`, `status: draft`, `owner`, `classification`, `tags`, `generated`, `sources`.
- Supuestos sin evidencia van a `## Supuestos y Brechas Pendientes de Evidencia` con `x-condition: has-assumptions`. Nada de `TBD` ni secciones vacías: se devuelven preguntas bloqueantes.
- Un resultado `READY` no aprueba el gate: lo aprueba solo un humano.
