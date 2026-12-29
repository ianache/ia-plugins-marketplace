# Homologación del core y workflow de los plugins

Estado: borrador pendiente de aprobación. No se ha escrito código ni se ha confirmado nada en git.

## Intención

Que todos los plugins que siguen un flujo con gates usen un único core, `iap_kbm_core` (paquete en `plugins/scripts/iap_kbm_core`, versión 0.5.0), y que todos sus runs tengan el mismo formato y los mismos comandos. Un run se lee igual en cualquier plugin: `.iap_kbm/<plugin>/runs/<run-id>/` con `run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`, `events.jsonl`, `tasks/` y `gates/`.

## Estado actual (inventario por lectura de código)

| Grupo | Plugins | Motor |
|---|---|---|
| Ya usan el paquete | architecture-design, business-knowledge, data-modeling-database-design, ddd-domain-design, microservice-api-design, project-management, requirements-engineering, solution-ideation, ssp-closure, ux-design | `iap_kbm_core` |
| Copia local de run_core | postman-test-automation | `scripts/run_core.py` propio |
| Motor propio sin core | infra-architecture-design, mobile-application-design, web-platform-design, ux-ui-design | `workflow.py` con código OKF duplicado |
| Orquestador de dominio propio | qa-design, uow-development-design | `qa_orchestrator.py`, `uow_orchestrator.py` |
| Sin motor de gates | bi-analytics, courses, kb-quality-consistency-assurance, kq, mobile-development, web-development | ninguno |

Corrección (tarea 1 del plan): el paquete **sí** tiene `waived-upstream`, `gate-evidence-path`, `strict_gate_evidence` y `validate_gate_evidence`. La copia local de postman no tiene estas dos últimas. Por tanto, el paquete contiene todo lo de la copia de postman y migrar postman no pierde funciones. El párrafo anterior, que decía lo contrario, era incorrecto.

## Objetivos

1. Un solo core: el paquete. Ningún plugin de la lista mantiene una copia de `run_core`.
2. Cada plugin solo declara su `SPEC` (tareas, gates, escenarios, controles propios). El core decide cómo se ejecuta.
3. Un formato de run común, comprobado por una prueba que falla si un plugin se aparta.
4. Las funciones que solo tiene el COMSATEL y que hacen falta (por ejemplo `waived-upstream`) se portan al paquete como versión nueva, no se copian en los plugins.

## No objetivos

- Reescribir la lógica de dominio de cada plugin (qué tareas hay, qué comprueba cada gate).
- Tocar el catálogo COMSATEL. Eso sería un trabajo aparte.
- Migrar los plugins sin motor de gates. Necesitan un diseño propio antes.
- Migrar qa-design y uow-development-design en este lote: su orquestador de dominio es parte de su lógica y requiere diseño aparte.

## Enfoque elegido

Opción 1: el paquete `iap_kbm_core` como core único. Descartadas: copiar el core COMSATEL a todos los plugins (las copias se desalinean, como ya ocurre en el catálogo COMSATEL) y mantener dos motores con un adaptador (dos motores para siempre).

## Partes

1. **Comparación de comportamiento.** Ejecutar los mismos casos de prueba sobre ambos cores para las funciones de gates, deriva y promoción. Resultado: lista de lo que falta en el paquete.
2. **Portar lo que falte al paquete** como versión 0.6.0, con pruebas. No se modifican los plugins en este paso.
3. **Migrar postman-test-automation** a importar el paquete y borrar su copia local.
4. **Migrar los cuatro motores propios** (infra, mobile, web-platform, ux-ui): su `workflow.py` pasa a declarar un `SPEC`, y se borra el código OKF duplicado.
5. **Prueba de formato común:** para cada plugin migrado, comprobar que el run tiene los mismos archivos y `schema_version`.
6. **Documentación:** actualizar STD-RUN-001 para que el paquete sea la referencia.

## Decisiones que tomo yo (corregibles)

- Los runs existentes en `.iap_kbm/` se leen con `migrate-run` del core, no se reescriben a mano.
- El paquete se instala igual que ahora, con `core_bootstrap`; no cambia el modo de instalación.
- El primer lote son los cuatro motores propios y postman. Los demás plugins ya usan el paquete.

## Lo que queda para el constructor

- El `SPEC` exacto de cada plugin migrado.
- Las pruebas de regresión por plugin.
- El plan de ejecución (paso siguiente, con la skill de planes).

## Revisión del constructor (hecha por mí, sin subagente)

Preguntas que un constructor haría y que este texto no responde:
- ¿Hay runs en curso en `.iap_kbm/` de estos plugins? Si los hay, hay que migrarlos antes de cambiar el core. Lo compruebo al empezar la parte 3.
- ¿Qué versión de `iap_kbm_core` fijan hoy los plugins? Hay que comprobarlo antes de subir la versión.
