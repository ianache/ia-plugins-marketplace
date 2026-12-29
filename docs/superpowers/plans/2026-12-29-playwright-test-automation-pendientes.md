# playwright-test-automation: pendientes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cerrar lo que la v0.1.0 deja sin probar: ejecución real de Playwright contra un AUT y compatibilidad del run con el visor de runs.

**Architecture:** La v0.1.0 ya tiene orquestador, skills T01–T06, `scripts/workflow.py` sobre `run_core.main` y las pruebas de ubicación bajo `codebase/<aut>/`. Este plan no reescribe nada de eso. Añade una aplicación de prueba mínima dentro del propio plugin para ejercitar el ciclo real y comprueba que el visor lee el run tal cual.

**Tech Stack:** Python 3 (`unittest`), `iap_kbm_core` (`run_core`), Node.js y `@playwright/test` para la ejecución real, `plugins/scripts/run_viewer` para la lectura.

**Spec:** Nota de entrega `C:\Users\ilver\AppData\Roaming\Claude\side-session-notes\local_2fa934d3-3a03-4827-82c0-ad672e3ae690\playwright-test-automation-handoff.md`. No hay spec formal; la nota fija el alcance.

## Global Constraints

- Las automatizaciones y documentos del AUT van solo bajo `codebase/<aut>/`.
- Solo siglas OKF ya registradas en STD-OKF-001 v0.4.0-stable (QFA, QTE, TDR, TDA, AT, QER, EXEC, EVD).
- Sin commits ni push sin confirmación explícita del usuario.
- La copia de STD-OKF-001 en `standards/` debe seguir idéntica al maestro.

## Review Focus

1. El AUT de prueba tiene una ruta distinta de `codebase/<aut>/` y el orquestador la acepta por error: el run debe rechazarla en `check`.
2. Un spec `.ts` escrito en `codebase/<aut>/e2e/tests/` que no pasa: `complete` no debe marcar la tarea DONE sin evidencia de ejecución.
3. Un run con gates aprobados y un fichero de evidencia modificado después: el ledger debe marcarlo como alterado.
4. Un run antiguo (versión de pathmap distinta) abierto por el visor: debe mostrarse, no romper el listado.
5. Un AUT con mayúsculas o espacios en la petición: debe rechazarse antes de crear carpetas.

## Task 1: Aplicación de prueba mínima como AUT

**Files:**
- Create: `plugins/playwright-test-automation/tests/fixtures/aut-demo/codebase/demo-web/e2e/playwright.config.ts`
- Create: `plugins/playwright-test-automation/tests/fixtures/aut-demo/codebase/demo-web/e2e/tests/login.spec.ts`
- Create: `plugins/playwright-test-automation/tests/fixtures/aut-demo/codebase/demo-web/index.html`

**Interfaces:**
- Consumes: nada.
- Produces: un AUT llamado `demo-web` con una página de login (`index.html`) y un spec que pasa contra ella. Lo usa Task 2 y Task 3.

- [ ] **Step 1: Escribir el spec que debe fallar primero**

`login.spec.ts` debe afirmar: al enviar usuario `demo` con contraseña `demo`, aparece el texto `Bienvenido` (exacto). Con `index.html` vacío el test falla con "element not found".

- [ ] **Step 2: Ejecutar y comprobar el fallo**

Run: `cd plugins/playwright-test-automation/tests/fixtures/aut-demo/codebase/demo-web && npx playwright test`
Expected: FAIL con un error de localizador o de aserción.

- [ ] **Step 3: Implementar `index.html` y `playwright.config.ts`**

La página tiene un formulario con campos `usuario` y `contrasena` (etiquetas accesibles) y un botón `Entrar`. Al enviar con las credenciales de prueba muestra `Bienvenido`. La config apunta a `index.html` con `webServer` estático y un único proyecto `chromium`.

- [ ] **Step 4: Ejecutar y comprobar que pasa**

Run: `cd plugins/playwright-test-automation/tests/fixtures/aut-demo/codebase/demo-web && npx playwright test`
Expected: 1 passed.

- [ ] **Step 5: Revisión del alcance**

Confirmar que la fixture no entra en el paquete publicado del plugin (`.gitignore` o exclusión explícita) si el plugin se distribuye como carpeta completa. Decidir ahí, no aquí.

## Task 2: Prueba de ejecución real del run (T01–T06)

**Files:**
- Create: `plugins/playwright-test-automation/tests/test_real_execution.py`
- Modify: `plugins/playwright-test-automation/scripts/workflow.py` solo si la prueba revela un fallo de ubicación.

**Interfaces:**
- Consumes: `demo-web` de Task 1; `workflow.py` (comandos `init`, `approve-gate`, `start`, `review`, `complete`, `check`).
- Produces: una prueba que demuestra el ciclo completo con ejecución real de `npx playwright test` y que el ledger registra la evidencia.

- [ ] **Step 1: Escribir la prueba que falla**

Test `test_ciclo_con_ejecucion_real`: copia la fixture a un workspace temporal, hace `init --aut demo-web`, recorre G0 → T06, y en T06 ejecuta Playwright y registra como evidencia el informe JSON. Afirma que `check` devuelve `problems: []` y que la evidencia del ledger tiene `sha256`.

- [ ] **Step 2: Ejecutar y comprobar el fallo**

Run: `cd plugins/playwright-test-automation && python -m unittest tests.test_real_execution -v`
Expected: FAIL (aún no existe el flujo de ejecución).

- [ ] **Step 3: Implementar el flujo mínimo**

Sin API nueva: la prueba llama a `subprocess` con `npx playwright test --reporter=json` y pasa el fichero resultante a `complete --evidence`. Si `npx` no está disponible, la prueba se salta con `unittest.skipUnless` y lo dice en la salida.

- [ ] **Step 4: Ejecutar y comprobar que pasa**

Run: `cd plugins/playwright-test-automation && python -m unittest tests.test_real_execution -v`
Expected: OK (o SKIP con motivo explícito si no hay Node).

## Task 3: Compatibilidad con el visor de runs

**Files:**
- Create: `plugins/playwright-test-automation/tests/test_viewer_compat.py`

**Interfaces:**
- Consumes: un run creado por Task 2 en un workspace temporal.
- Produces: confirmación de que `plugins/scripts/run_viewer/server.py` lista y lee el run sin cambios en el visor.

- [ ] **Step 1: Escribir la prueba que falla**

Test que, con un run de `playwright-test-automation`, llama al lector del visor (el que lista runs) y afirma que aparece con `plugin == 'playwright-test-automation'`, `aut == 'demo-web'` y el estado de sus gates.

- [ ] **Step 2: Ejecutar y comprobar el fallo**

Run: `cd plugins/scripts && python -m unittest test_run_viewer -v`
Expected: la prueba nueva falla si el visor no reconoce el plugin.

- [ ] **Step 3: Ajustar solo si falla**

Si el visor no lo lista, el cambio va en el visor (no en el plugin) y debe pasar por aprobación humana, porque `plugins/scripts` es compartido. No lo cambies sin confirmación.

- [ ] **Step 4: Ejecutar y comprobar que pasa**

Run: `cd plugins/scripts && python -m unittest test_run_viewer -v`
Expected: OK, sin tocar los tests existentes.

## Task 4: Verificación de pendientes y cierre

**Files:**
- Modify: `plugins/playwright-test-automation/CHANGELOG.md` (sección `[Sin publicar]`).

**Interfaces:**
- Consumes: resultados de Tasks 1–3.
- Produces: entrada de changelog y estado final.

- [ ] **Step 1: Ejecutar la suite completa del plugin**

Run: `cd plugins/playwright-test-automation && python -m unittest discover -s tests -v`
Expected: OK, con el número de pruebas de v0.1.0 (16) más las nuevas; cualquier SKIP explicado.

- [ ] **Step 2: Registrar el cambio**

Añadir en `[Sin publicar]`: fixture `demo-web`, prueba de ejecución real y compatibilidad con el visor. Si el visor requirió cambio, decidirlo antes de publicar.

- [ ] **Step 3: No commitear**

El commit lo decide el usuario.

---

## Self-review

1. **Cobertura del alcance:** ejecución real → Task 2; visor → Task 3; los cinco puntos de Review Focus tienen prueba o se declaran fuera (ver abajo).
2. **Pasos:** Task 1 Step 5 es una decisión abierta sobre la distribución de la fixture. Se deja a la persona que ejecute, con la recomendación de excluirla del paquete.
3. **Tipos:** los comandos del CLI son los de `workflow.py` v0.1.0 (`init`, `approve-gate`, `start`, `review`, `complete`, `check`).
4. **Review Focus:** 1 y 5 ya están cubiertas por `test_codebase_location.py`. 2 y 3 requieren las pruebas de Task 2 (evidencia y hash). 4 requiere el lector del visor en Task 3.
5. **Proporción:** el plan no contiene código de implementación; solo nombres, valores y comandos.

## Execution Handoff

Plan guardado en `docs/superpowers/plans/2026-12-29-playwright-test-automation-pendientes.md`. Revísalo y dime qué enfoque prefieres:

- **Subagent-driven**: un subagente nuevo por tarea y revisión independiente antes de la siguiente. Más riguroso; más coste.
- **Native**: lo implemento yo en esta sesión y revisa un revisor al final. Más barato y rápido.

Recomiendo **Native**, porque son cuatro tareas pequeñas con dependencias lineales y el coste de un error es bajo (no hay commit ni publicación). ¿El plan captura lo que quieres y qué enfoque usamos?
