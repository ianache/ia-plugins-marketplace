---
name: postman-test-case-automator
description: Implementación de TC aprobados en Postman Collection v2.1 con Assertions y trazabilidad.
metadata:
  version: 0.1.0
  gate: "G4 (Automation Implementation Ready)"
  inputs: "Collection Design, TC, OpenAPI, TDA, FDT"
  outputs: "postman.json, tc-request-mapping.yaml, propuesta G4"
  outputs:
    - type: TC-MAPPING
      description: "Test Case Mapping"
      path: "testing/<microservice>/"
---

# postman-test-case-automator (T04)

**MVP 2: Test Automation.** Implementar TC aprobados en Collection v2.1. Requests, scripts, Assertions. Traducir oráculos. Mantener trazabilidad TC-request.

## Procedimiento

1. Para cada TC: implementar Setup, Execute, Verify, Teardown según aplicabilidad
2. Crear requests en Postman con Pre-request scripts y Tests scripts
3. Traducir oráculos de AC a Assertions (Chai syntax)
4. Documentar objetivo y AC literales en request description
5. Usar baseUrl y tokens por rol mediante variables
6. Generar tc-request-mapping.yaml con trazabilidad
7. **Producir TC-MAPPING.md** (OKF documento con frontmatter type: TC-MAPPING, status: draft) en testing/<microservice>/mapping/: tabla de TC → request, cobertura
8. Proponer G4 con TC-MAPPING.md como evidencia

## Gate: G4 Automation Implementation Ready

Criterio: Implementación completa, trazable, oráculos preservados.
Bloqueo: Oráculos ambiguos, endpoints inexistentes, TC sin trazabilidad.
Propuesta: evidence_ref → postman.json, tc-request-mapping.yaml
