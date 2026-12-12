---
name: ui-atomic-design-system-designer
description: Usar cuando se necesite diseñar atomic design y design tokens reutilizables en el proceso UX/UI gobernado de COMSATEL; coordinar con el orchestrator y aprobación humana G3.
metadata:
  version: "0.3.0"
---
# ui-atomic-design-system-designer

## Objetivo
Diseñar Atomic Design y Design Tokens reutilizables. Ejecutar: definir Atoms/Molecules/Organisms/Templates/Pages, CMP y TKN gobernados. No implementar código de producción ni alterar decisiones de Web/Mobile.

## Recursos de este skill
- `references/contract.md` — entradas, salidas, bloqueos y consumidores.
- `references/technical-guidance.md` — procedimiento específico, reglas y anti-patterns.
- `references/gate-checklist.md` — criterios del gate G3.
- `templates/deliverable.md` — plantilla OKF conceptual, sujeta al catálogo aprobado.
- `templates/gate-evidence.json` — estructura de evaluación y solicitud de aprobación.
- `scripts/validate.py` — validador de frontmatter y perfil mínimo.
- `examples/README.md` — caso sintético de CL2.
- `assets/README.md` — convenciones de anexos y diagramas.

## Contrato
**Entradas:** SCR, estándares corporativos, librerías Figma y restricciones de plataforma.

**Salidas:** design-system/atomic-component-catalog.md; design-system/design-tokens.md; design-system/platform-adaptation.md. Salvo los archivos operativos del orchestrator, guardar bajo `design/ux-ui/<run-id>/`.

## Ejecución
1. Leer `references/contract.md`, `references/technical-guidance.md` y las fuentes existentes.
2. Verificar alcance, escenario, versiones y aprobaciones previas; si faltan, registrar bloqueo.
3. Producir cada entregable con trazabilidad explícita, decisiones, supuestos y preguntas abiertas.
4. Aplicar `templates/deliverable.md` y validar cada Markdown con `scripts/validate.py`.
5. Evaluar `references/gate-checklist.md` y generar evidencia; solicitar revisión humana.
6. Informar al orchestrator rutas, cambios, riesgos, evidencias y dependencias posteriores.

## Restricciones
- Gestionar plan, gates, evidencias y estado exclusivamente en `.iap_kbm/ux-ui-design/runs/<run-id>/`.
- Producir documentos con STD-OKF-001 v0.4.0-stable; nunca inventar `verified`, fuentes, aprobación o acceso a Figma/Stitch/Claude Design.
- Tipos UXR/FLW/SCR/CMP/TKN/HOF están **aprobados** en STD-OKF-001 v0.4.0-stable.
- El diseño es multiplataforma; Web y Mobile realizan el mapeo técnico posterior.
- Si hay contradicción de fuentes o falta evidencia crítica, registrar pregunta abierta y bloquear gate.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill genera especificaciones UI que dependen de línea base de ux-design. Si continúa sin esa línea base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Gate
G3: CMP/TKN con IDs, variantes, estados, accesibilidad y versionado; sin Angular/Flutter. El skill propone; un humano autorizado aprueba y el orchestrator registra.


## CA-04.2

**Protocolo de Emisión (CA-04.2):**

No emitir secciones vacías, TBD, TODO o `por definir`. Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de emitir "## Criterios de Aceptación" vacío, responder: "¿Cuáles son los 3 criterios de aceptación clave para esta US?"
