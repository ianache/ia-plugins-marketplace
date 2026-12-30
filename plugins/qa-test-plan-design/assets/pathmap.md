# qa-test-plan-design — Pathmap

Las rutas de cada tipo documental, sus plantillas y el estado frente a STD-OKF-001 viven en [`pathmap.json`](pathmap.json). Este archivo fija las reglas.

## Reglas

1. Todo documento generado tiene una plantilla en `templates/` y su ruta figura en `templates` de `pathmap.json`. Un tipo sin plantilla no se genera.
2. Todo tipo tiene un `document_types` con su subcarpeta bajo `testing/<dsp>/<ssp>/`. `<ssp>` es el SSP-NNN del sprint; sin SSP vale `SSP-000` (`ssp_default`). Así, dos SSP del mismo DSP nunca escriben en la misma ruta. Un tipo sin mapeo queda bloqueado; no se inventan rutas.
3. Un tipo que no está en el catálogo STD-OKF-001 se declara en `standard.not_registered`. Su incorporación se propone al catálogo y se aprueba con HIL antes de usarlo como documento OKF.
4. Las plantillas se copian desde `qa-design` mientras ese plugin exista; al retirarlo, son la fuente de verdad de este plugin.
