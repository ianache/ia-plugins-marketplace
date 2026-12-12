---
name: ux-ui-design-orchestrator
description: Usar cuando se necesite coordinar el workflow ux/ui y sus gates g0–g6 en el proceso UX/UI gobernado de COMSATEL; coordinar con el orchestrator y aprobación humana G0–G6.
metadata:
  version: "0.3.0"
---
# ux-ui-design-orchestrator

## Objetivo
Coordinar el workflow UX/UI y sus gates G0–G6. Ejecutar: planificar, activar skills, registrar dependencias y solicitar aprobaciones. No implementar código de producción ni alterar decisiones de Web/Mobile.

## Recursos de este skill
- `references/contract.md` — entradas, salidas, bloqueos y consumidores.
- `references/technical-guidance.md` — procedimiento específico, reglas y anti-patterns.
- `references/gate-checklist.md` — criterios del gate G0–G6.
- `templates/deliverable.md` — plantilla OKF conceptual, sujeta al catálogo aprobado.
- `templates/gate-evidence.json` — estructura de evaluación y solicitud de aprobación.
- `scripts/validate.py` — validador de frontmatter y perfil mínimo.
- `examples/README.md` — caso sintético de CL2.
- `assets/README.md` — convenciones de anexos y diagramas.

## Contrato
**Entradas:** solicitud de diseño, escenario, fuentes, roles aprobadores.

**Salidas:** .iap_kbm/ux-ui-design/runs/<run-id>/plan.yaml; .iap_kbm/ux-ui-design/runs/<run-id>/gate-register.json. Salvo los archivos operativos del orchestrator, guardar bajo `design/ux-ui/<run-id>/`.

## Ejecución
1. Leer `references/contract.md`, `references/technical-guidance.md` y las fuentes existentes.
2. Verificar alcance, escenario, versiones y aprobaciones previas; si faltan, registrar bloqueo.
3. Producir cada entregable con trazabilidad explícita, decisiones, supuestos y preguntas abiertas.
4. Aplicar `templates/deliverable.md` y validar cada Markdown con `scripts/validate.py`.
5. Evaluar `references/gate-checklist.md` y generar evidencia; solicitar revisión humana.
6. Informar al orchestrator rutas, cambios, riesgos, evidencias y dependencias posteriores.

## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere línea base upstream (p.ej., requirements-engineering, architecture-design o web-platform-design) sin `status: stable`, propagar `x-condition: waived-upstream` a todos los documentos OKF generados (specs de UI, flujos de usuario) y bloquear su promoción a `stable` hasta que se cierren las brechas. Registrar en `ledger.yaml` la decisión y justificación.

## Restricciones
- Gestionar plan, gates, evidencias y estado exclusivamente en `.iap_kbm/ux-ui-design/runs/<run-id>/`.
- Producir documentos con STD-OKF-001 v0.4.0-stable; nunca inventar `verified`, fuentes, aprobación o acceso a Figma/Stitch/Claude Design.
- Tipos UXR/FLW/SCR/CMP/TKN/HOF están **aprobados** en STD-OKF-001 v0.4.0-stable.
- El diseño es multiplataforma; Web y Mobile realizan el mapeo técnico posterior.
- Si hay contradicción de fuentes o falta evidencia crítica, registrar pregunta abierta y bloquear gate.

## Gate
G0–G6: G0 alcance; G1 requerimientos; G2 pantallas; G3 sistema visual; G4 prototipo; G5 calidad; G6 handoff. El skill propone; un humano autorizado aprueba y el orchestrator registra.

## Promoción a `stable` y reapertura

- Al ejecutar `approve-gate` con un actor `human:<id>`, el script pone `status: stable` en el frontmatter de los artefactos que cubre el gate, deja `x-condition` en `null` (si la clave existía) y registra los archivos y su hash en el registro del gate (`artifacts`). Solo cambia esas líneas del frontmatter; no toca el cuerpo ni escribe `verified`.
- Las skills especialistas dejan sus artefactos en `draft`: nunca asignan `stable`.
- `reopen-gate` (solo `human:`, con motivo) anula la aprobación: los artefactos del gate vuelven a `draft` y los gates posteriores ya aprobados quedan `at_risk` como señal. `accept-risk` (solo `human:`) registra que se acepta ese riesgo sin reabrirlos.
- `reopen-task` reabre una tarea terminada; si su gate estaba aprobado, también se reabre.
- Un artefacto aprobado que se edita después de la aprobación vuelve a `draft` y reabre su gate; el script lo detecta por hash en el siguiente comando.
- `approve-gate` no autentica identidad: registra la declaración `human:` recibida. Ver `STD-OKF-001-v0.4.0-stable.md` y `scripts/workflow.py <comando> --help`.
- Gates aprobados antes de esta regla no tienen `artifacts` en su registro y sus documentos siguen en `draft`: para promoverlos, un humano ejecuta `reopen-gate` y luego `approve-gate` con su propio actor `human:<id>` (los gates posteriores quedan `at_risk` y se resuelven con `accept-risk`). Ningún agente promueve sin esa decisión.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
