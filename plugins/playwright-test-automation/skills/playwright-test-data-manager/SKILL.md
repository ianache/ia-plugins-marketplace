---
name: playwright-test-data-manager
description: Use when definir requisitos y activos de datos de prueba de automatizaciones Playwright: aislamiento, privacidad, fixtures y limpieza (TDR/TDA).
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  task: T03
  gate: G3
---

# Playwright Test Data Manager

Define qué datos requiere cada TC (TDR) y cómo se materializan sin PII real (TDA): fixtures, factories, seeds y limpieza.

## Entrada (contrato)

- QTE aprobado (G2).
- TC/ATC y superficie del QFA.

## Salida (contrato)

- `codebase/<aut>/e2e/docs/TDR.md` (tipo TDR): entidades, invariantes, clases de equivalencia, estado esperado, aislamiento, privacidad y limpieza.
- `codebase/<aut>/e2e/data/TDA.md` (tipo TDA) y ficheros de fixtures bajo `codebase/<aut>/e2e/fixtures/`. Sin credenciales ni datos reales.

## Reglas

- Todo fichero producido vive bajo `codebase/<aut>/` (`e2e/` para pruebas). Nunca fuera del componente web del AUT.
- Documentos OKF con frontmatter STD-OKF-001 v0.4.0-stable: `type`, `id`, `title`, `description`, `version`, `status: draft`, `owner`, `classification`, `tags`, `generated`, `sources`.
- Supuestos sin evidencia van a `## Supuestos y Brechas Pendientes de Evidencia` con `x-condition: has-assumptions`. Nada de `TBD` ni secciones vacías: se devuelven preguntas bloqueantes.
- Un resultado `READY` no aprueba el gate: lo aprueba solo un humano.
