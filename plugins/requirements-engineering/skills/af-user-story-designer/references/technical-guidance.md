# Guía técnica — af-user-story-designer

Objetivo: Refinar User Stories individuales, INVEST, backlog e identificación HU.

Capacidades originales preservadas: af-user-story-refiner.

No fusionar conceptos diferentes en una misma afirmación. Para cada salida declarar relaciones `produced_by`, `sources`, `related`, `status`, y control de cambios.

Cuerpo de la historia: los términos se definen en `**Definiciones:**` antes de usarlos en un criterio; cada criterio tiene un Then observable; las preguntas abiertas indican owner y criterio bloqueado; la evidencia va en `**Evidencia (no es criterio):**`. Todo documento OKF citado lleva enlace relativo a la KB. Las dependencias forman un grafo acíclico declarado en `**Depende de:**` y reflejado en `related`. Verificación: `scripts/us_body.py`.

Historias trazadas sin inventar reglas, con ID `RCP-NNN-US-NNN` globalmente único. El ID es el `concept_id` que usa `gitlab-work-publisher` para enlazar la historia con su issue; no se renumera ni se reutiliza. Migración de historias existentes (p. ej. `CL2-US-014`): asignar un ID nuevo con `us_ids.py next --rcp RCP-NNN`, mover el anterior a `legacy_id`, renombrar el archivo y actualizar los `related` y enlaces que lo citan.
