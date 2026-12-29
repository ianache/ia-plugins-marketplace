# Checklist de gates

| Gate | Tarea | Qué debe comprobar el humano |
| :--- | :--- | :--- |
| G0 | entrada | AUT y componente confirmados; SSP-xxx y fuentes (TC/ATC) citados; alcance del sprint claro. |
| G1 | T01 | QFA: TC/ATC trazados, riesgos y ambigüedades explícitos, supuestos aislados en `## Supuestos y Brechas Pendientes de Evidencia`. |
| G2 | T02 | QTE: harness Playwright, estructura bajo `codebase/<aut>/e2e/`, entornos y política de datos de ejecución. |
| G3 | T03 | TDR/TDA: datos sin PII real, aislamiento y limpieza definidos. |
| G4 | T04 | AT por TC aprobado, código bajo `codebase/<aut>/e2e/`, selectores estables (roles, test-id). |
| G5 | T05 | QER: hallazgos de revisión cerrados o aceptados por humano. |
| G6 | T06 | EXEC/EVD: ejecución con evidencia verificable (hash, traza, capturas). |

Regla: `READY` del skill no aprueba. Solo `approve-gate --actor human:<id> --evidence <ruta>`.
