---
name: playwright-automation-designer
description: Use when diseñar la estructura de automatización Playwright de un AUT: harness, Page Objects, fixtures, entornos y política de ejecución (QTE).
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  task: T02
  gate: G2
---

# Playwright Automation Designer

Diseña el harness Playwright del AUT: configuración, convenciones de carpetas, page objects, fixtures, entornos y estrategia de ejecución. No escribe los specs (eso es T04).

## Entrada (contrato)

- QFA aprobado (G1).
- Componente web del AUT (shell, micro-UI o aplicación) y rutas de arranque en entornos de prueba.

## Salida (contrato)

- `codebase/<aut>/e2e/docs/QTE.md` (tipo QTE): plan de ejecución, estructura de carpetas, convención de nombres, configuración de proyectos Playwright (navegadores, workers, reintentos), entornos y harness.

## Reglas

- Todo fichero producido vive bajo `codebase/<aut>/` (`e2e/` para pruebas). Nunca fuera del componente web del AUT.
- Documentos OKF con frontmatter STD-OKF-001 v0.4.0-stable: `type`, `id`, `title`, `description`, `version`, `status: draft`, `owner`, `classification`, `tags`, `generated`, `sources`.
- Supuestos sin evidencia van a `## Supuestos y Brechas Pendientes de Evidencia` con `x-condition: has-assumptions`. Nada de `TBD` ni secciones vacías: se devuelven preguntas bloqueantes.
- Un resultado `READY` no aprueba el gate: lo aprueba solo un humano.
