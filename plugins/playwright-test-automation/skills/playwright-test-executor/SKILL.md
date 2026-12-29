---
name: playwright-test-executor
description: Use when ejecutar la suite Playwright de un AUT y registrar ejecuciones y evidencias verificables (EXEC/EVD).
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  task: T06
  gate: G6
---

# Playwright Test Executor

Ejecuta la suite Playwright del AUT, normaliza resultados y registra cada ejecución y su evidencia con hash.

## Entrada (contrato)

- Código revisado (G5) bajo `codebase/<aut>/e2e/`.
- Entorno de prueba del AUT y datos de TDA.

## Salida (contrato)

- `codebase/<aut>/e2e/docs/EXEC.md` (tipo EXEC): modo de ejecución, entorno, ejecutor, resultado y marcas de tiempo.
- `codebase/<aut>/e2e/docs/evidence/` (tipo EVD): informes, trazas y capturas con `sha256`.

## Reglas

- Todo fichero producido vive bajo `codebase/<aut>/` (`e2e/` para pruebas). Nunca fuera del componente web del AUT.
- Documentos OKF con frontmatter STD-OKF-001 v0.4.0-stable: `type`, `id`, `title`, `description`, `version`, `status: draft`, `owner`, `classification`, `tags`, `generated`, `sources`.
- Supuestos sin evidencia van a `## Supuestos y Brechas Pendientes de Evidencia` con `x-condition: has-assumptions`. Nada de `TBD` ni secciones vacías: se devuelven preguntas bloqueantes.
- Un resultado `READY` no aprueba el gate: lo aprueba solo un humano.
