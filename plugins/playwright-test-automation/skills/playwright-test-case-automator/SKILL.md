---
name: playwright-test-case-automator
description: Use when implementar en Playwright una automatización por cada Test Case aprobado: specs, page objects y mapeo TC → AT bajo codebase/<AUT>/e2e.
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  task: T04
  gate: G4
---

# Playwright Test Case Automator

Implementa un AT por TC aprobado. Genera specs Playwright, page objects y configuración bajo `codebase/<aut>/e2e/`, y documenta el mapeo TC → AT.

## Entrada (contrato)

- TDR/TDA aprobados (G3), QTE aprobado (G2) y TC/ATC aprobados.
- Repositorio del componente web del AUT (ruta bajo `codebase/<aut>/`).

## Salida (contrato)

- `codebase/<aut>/e2e/docs/AT/<TC-ID>.md` (tipo AT), uno por TC, con TC primario, framework, datos y ejecución.
- Código: `codebase/<aut>/e2e/playwright.config.ts`, `codebase/<aut>/e2e/pages/`, `codebase/<aut>/e2e/tests/*.spec.ts`.
- Selectores por rol o `data-testid`; sin esperas fijas; sin dependencia entre specs.

## Reglas

- Todo fichero producido vive bajo `codebase/<aut>/` (`e2e/` para pruebas). Nunca fuera del componente web del AUT.
- Documentos OKF con frontmatter STD-OKF-001 v0.4.0-stable: `type`, `id`, `title`, `description`, `version`, `status: draft`, `owner`, `classification`, `tags`, `generated`, `sources`.
- Supuestos sin evidencia van a `## Supuestos y Brechas Pendientes de Evidencia` con `x-condition: has-assumptions`. Nada de `TBD` ni secciones vacías: se devuelven preguntas bloqueantes.
- Un resultado `READY` no aprueba el gate: lo aprueba solo un humano.
