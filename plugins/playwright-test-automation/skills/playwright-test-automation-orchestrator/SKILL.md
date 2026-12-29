---
name: playwright-test-automation-orchestrator
description: Use when planificar, coordinar y controlar la automatización funcional con Playwright de un AUT (T01-T06, gates G0-G6) sobre iap_kbm_core, dejando todo bajo codebase/<AUT>/.
metadata:
  version: 0.1.0
  plugin: playwright-test-automation
  owner: team:quality-engineering
---

# Playwright Test Automation Orchestrator

Coordina seis skills especializados. No escribe código de pruebas ni aprueba gates: planifica, registra estado y exige decisiones humanas.

## Entradas

| Campo | Obligatorio | Descripción |
| :--- | :--- | :--- |
| `aut` | Sí | Application under test. Si el usuario no lo da, T01 lo propone desde los TC/ATC del SSP-xxx y el humano lo confirma en G0. Minúsculas, dígitos y guiones. |
| `component` | Sí | `shell`, `micro-ui` o `web-app`. |
| `sprint_ssp` | No | Referencia SSP-xxx del alcance del sprint. |
| `scenario` | Sí | `greenfield`, `brownfield`, `evolution` o `regression`. |
| `workspace` | Sí | Carpeta que contiene `.iap_kbm/` y el componente web. |

## Salidas

- Run en `.iap_kbm/playwright-test-automation/runs/<run-id>/`: `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl`, `tasks/`, `gates/`.
- Entregables solo en `codebase/<aut>/e2e/` (ver `assets/pathmap.json`).

## Tareas y gates

| Tarea | Skill | Gate | Salida |
| :--- | :--- | :--- | :--- |
| T01 | playwright-context-impact-analyzer | G1 | QFA |
| T02 | playwright-automation-designer | G2 | QTE |
| T03 | playwright-test-data-manager | G3 | TDR, TDA |
| T04 | playwright-test-case-automator | G4 | AT + código Playwright |
| T05 | playwright-automation-reviewer | G5 | QER |
| T06 | playwright-test-executor | G6 | EXEC, EVD |

## Invariantes

1. Toda salida del plan cuelga de `codebase/<aut>/`. `check` lo verifica y rechaza rutas fuera o con `..`.
2. Un `READY` no equivale a `APPROVED`: solo `--actor human:<id>` con evidencia aprueba un gate.
3. La tarea T04 no arranca sin G3 aprobado; cada tarea exige revisión (`review`) antes de `complete`.
4. Documentos `.md` de salida se validan con `validate_okf_file` (STD-OKF-001 v0.4.0-stable) en `check`.
5. Sin AUT no hay run: el orquestador no inventa un nombre de componente.

## Comandos

```powershell
python plugins/playwright-test-automation/scripts/workflow.py init --workspace . --run-id RUN-20261229-001 --aut shop-web --component web-app --scenario greenfield
python plugins/playwright-test-automation/scripts/workflow.py start --workspace . --run-id RUN-20261229-001 --task T01 --actor human:ana
python plugins/playwright-test-automation/scripts/workflow.py check --workspace . --run-id RUN-20261229-001
```

## Referencias

- `contracts/skill-io.yaml`: contrato de entrada/salida de cada skill.
- `references/gate-checklist.md`: qué revisa cada gate.
- Estándar: `standards/STD-OKF-001-v0.4.0-stable.md`.
