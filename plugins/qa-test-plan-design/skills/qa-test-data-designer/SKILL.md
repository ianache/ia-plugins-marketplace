---
name: qa-test-data-designer
description: Usar cuando los casos de prueba de un plan deban tener sus datos definidos con particiones de equivalencia, valores límite, un pool de datos por caso y datos para los puntos de verificación, sin materializar ningún dato.
metadata:
  version: "0.1.0"
---

# qa-test-data-designer

Define **qué datos** usa cada caso de prueba y **con qué valores** se verifica. No crea fixtures, seeds ni datos en ningún entorno: eso lo hacen `postman-test-automation` y `playwright-test-automation` (TDA).

## Entradas

- TC aprobados (con su superficie, componente y `automation`).
- Requisitos de datos del plan: `TDR-*` existentes, si los hay.
- Reglas de negocio y oracles de cada TC (datos que el resultado esperado necesita).

## Qué produce

Para cada TC:

1. **Particiones de equivalencia.** Clases válidas e inválidas de cada entrada, con la regla de negocio que las separa.
2. **Valores límite.** Mínimo, máximo y sus vecinos, solo donde la partición tiene un borde.
3. **Pool de datos.** Conjunto de variantes que ejecutar, cada una con su clase origen, valores, y resultado esperado. Sin duplicados de la misma clase.
4. **Datos de puntos de verificación.** Los valores contra los que el oracle compara (importes, estados, mensajes), con su fuente normativa.

Se registran en el `TDR-*` del requisito (secciones de clases y límites) y, para el pool, en un fichero `test-data-pool-<TC-ID>.yaml` a partir de `templates/test-data-pool.yaml`.

## Reglas

- Cada valor del pool cita su partición o límite; un valor sin origen no entra.
- Ningún dato real ni credencial. Los datos personales se describen por clase, no por valor.
- Si una regla de negocio no define el borde, el caso queda como `AMB-*` (pregunta abierta), no se inventa el valor.
- El pool no se ejecuta aquí: es entrada para la automatización.

## Límites

- No elige el mecanismo de provisión (fixtures, API de alta, seed).
- No genera pares combinatorios (pairwise) en esta versión.
