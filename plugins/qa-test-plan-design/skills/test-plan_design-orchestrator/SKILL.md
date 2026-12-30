---
name: test-plan_design-orchestrator
description: Planifica y controla el planeamiento y diseño de pruebas sobre un DSP aprobado (status: stable): análisis QA, diseño de TC, datos de prueba y revisión, con gates G1 a G4 sobre iap_kbm_core (STD-RUN-001).
metadata:
  version: "0.2.0"
---

# test-plan_design-orchestrator

Orquesta cuatro tareas de planeamiento sobre un **DSP** aprobado. El run lo gestiona `iap_kbm_core`; este skill solo declara el `SPEC` del plugin en `scripts/workflow.py`.

## Requisito de entrada

El plan solo se inicia desde un DSP en `status: stable` en su frontmatter. `init` rechaza un documento ausente o en otro estado.

## Tareas y gates

| Tarea | Skill | Gate | Salidas |
| :-- | :-- | :-- | :-- |
| T01 | qa-feature-analyzer | G1 | QFA |
| T02 | qa-test-design | G2 | QTS, TSN, TC |
| T03 | qa-test-data-designer | G3 | TDR, pools de datos por TC |
| T04 | qa-test-design-reviewer | G4 | QTR (revisión independiente) |

Las rutas de salida están en `assets/pathmap.json` y cuelgan de `testing/<DSP-ID>/<SSP-ID>/`. Sin `--ssp-id` se usa `SSP-000`, para que crear SSP después no provoque colisiones. Un SSP distinto de `SSP-000` también debe estar en `status: stable`.

## Uso

```
python skills/test-plan_design-orchestrator/scripts/workflow.py init --dsp-id DSP-001 --dsp-path <ruta-del-dsp.md> --scenario greenfield [--ssp-id SSP-003 --ssp-path <ruta-del-ssp.md>] --workspace <repo> --run-id RUN-20261229-001
```

Los comandos `status`, `review`, `complete`, `propose-gate` y `approve-gate` son los de `iap_kbm_core`.

## Límites

- T01 a T02 dependen de skills que aún viven en `qa-design`; hasta migrarlos, el plan se puede inicializar pero no completar.
- No planifica sobre SSP en esta versión.
