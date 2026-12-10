# Guía técnica — biz-rules-modeler

Objetivo: Extraer reglas de negocio, estados, validaciones, permisos y excepciones con trazabilidad a fuentes y términos del glosario. Usar para BR; reglas de negocio; rules-traceability.

Skill movido desde `requirements-engineering` (antes `af-business-rules-modeler`, G2). Capacidades originales preservadas: `af-business-rule-extractor`. Glosario y modelo de información pasaron a `biz-glossary-curator` y `biz-information-model-designer`.

Una regla = una afirmación verificable: si el enunciado une dos reglas (p. ej. entrada por MR y aprobación de release), se separan en dos BR. El `rule_type` describe la forma de la regla (límite, validación, cálculo, permiso o alcance), no el área de negocio. El origen de la regla es una fuente de negocio; el código o las pruebas que la aplican son evidencia de implementación y nunca la fundamentan.

No fusionar conceptos diferentes en una misma afirmación. Para cada salida declarar `sources`, `related`, `status` y control de cambios. Marcar como pregunta abierta, con responsable, todo lo que las fuentes no respalden.
