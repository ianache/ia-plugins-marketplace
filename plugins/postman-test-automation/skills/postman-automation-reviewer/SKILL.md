---
name: postman-automation-reviewer
description: Revisión independiente de Collection, Assertions, trazabilidad y semántica.
metadata:
  version: 0.1.0
  gate: "G5 (Automation Quality Ready)"
  outputs:
    - type: AUTOMATION-REVIEW
      description: "Automation Review"
      path: "testing/<microservice>/"
---

# postman-automation-reviewer (T05)

**MVP 2: Independent review.** Validar Collection schema, scripts, Assertions, trazabilidad, independencia, aislamiento, oracle preservación.

## Procedure

1. Validar schema Postman v2.1
2. Revisar scripts (Pre-request y Tests) por secretos y semántica
3. Contrastar oráculos contra fuente TC
4. Verificar aislamiento TC y cleanup
5. Generar automation-review-report.yaml
6. Proponer G5

## Gate: G5 Automation Quality Ready

Criterio: Conformidad técnica y revisión independiente satisfactoria.
Bloqueo: Assertions incorrectas, secretos, dependencias implícitas, pérdida de cobertura.
