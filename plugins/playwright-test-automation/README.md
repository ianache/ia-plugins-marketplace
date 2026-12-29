# playwright-test-automation

Automatización de pruebas funcionales con Playwright, alineada con STD-OKF-001 y con `postman-test-automation`.

## Instalación

```
/plugin install playwright-test-automation --marketplace ianache/ia-plugins-marketplace
```

## Dónde queda cada cosa

- Automatizaciones y documentos OKF del AUT: `codebase/<aut>/e2e/` dentro del componente web (shell, micro-UI o aplicación).
- Estado del run (plan, ledger, gates, eventos): `.iap_kbm/playwright-test-automation/runs/<run-id>/`.
- `<aut>` lo define el usuario o se infiere de los TC/ATC del SSP-xxx del sprint (T01 lo propone; G1 lo confirma).

## Tareas y gates

| Tarea | Skill | Gate | Salida OKF |
| :--- | :--- | :--- | :--- |
| T01 | playwright-context-impact-analyzer | G1 | QFA |
| T02 | playwright-automation-designer | G2 | QTE |
| T03 | playwright-test-data-manager | G3 | TDR, TDA |
| T04 | playwright-test-case-automator | G4 | AT + código Playwright |
| T05 | playwright-automation-reviewer | G5 | QER |
| T06 | playwright-test-executor | G6 | EXEC, EVD |

G0 es la entrada (alcance y AUT). Un `READY` no aprueba un gate: solo `human:<id>` lo hace.

## Uso

```powershell
python plugins/playwright-test-automation/scripts/workflow.py init --workspace . --run-id RUN-20261229-001 --aut shop-web --component web-app --scenario greenfield
python plugins/playwright-test-automation/scripts/workflow.py status --workspace . --run-id RUN-20261229-001
python plugins/playwright-test-automation/scripts/workflow.py check --workspace . --run-id RUN-20261229-001
```

Pruebas: `cd plugins/playwright-test-automation && python -m unittest discover -s tests -v`.
