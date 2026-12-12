---
name: bi-dashboard-report-designer
description: Especifica dashboards e informes con audiencia, visualizaciones, filtros, drill-down y KPI mostrados. Produce DSH.
metadata:
  version: "0.4.0"
---

# BI Dashboard and Report Designer

Rol: **specialist**. Ejecutar solo con autorización del orquestador.

## Activación
Tarea T-05 (gate G5), después de G2 y G4 aprobados. Produce el tipo **DSH** (Dashboard and Report Specification).

## Entradas
Autorización del orquestador, KPI, DMD y BIC aprobados, y la guía de visualización que la organización adopte.

## Procedimiento
1. Por cada audiencia del BIC, definir los dashboards o informes que responden sus decisiones.
2. Para cada pantalla: propósito, audiencia, periodicidad, KPI mostrados (por referencia al catálogo KPI), dimensiones de filtro y niveles de drill-down.
3. Elegir la visualización por tipo de pregunta (comparación, tendencia, composición, distribución) y justificar la elección.
4. Definir interacciones: filtros globales, navegación entre pantallas y exportaciones.
5. Declarar reglas de presentación: unidades, redondeo, colores de umbral y tratamiento de datos faltantes.
6. Asignar acceso por rol y el filtro de seguridad por fila que requiera la audiencia (sin datos personales innecesarios).
7. Incluir wireframes en Mermaid o descripción por bloques cuando aporte claridad.

## Comportamiento por modo
- **GREENFIELD:** diseñar pantallas desde las audiencias del BIC; `artifact_action` = `CREATE`.
- **BROWNFIELD:** inventariar los dashboards existentes, mapearlos a KPI y marcar los que no tienen KPI definido.
- **EVOLUTION:** actualizar solo las pantallas que referencian KPI o medidas afectadas; el resto queda `NO_CHANGE`.

## Salida
Plantilla obligatoria: `assets/artifact.md` (estructura, definición y contenido mínimo de cada sección).
`BI-DSH-NNN-<slug>.md` en `./bi/dashboards/`, con frontmatter OKF (`type: DSH`, `ciclo de vida: draft`, `id: BI-DSH-NNN`, `related` con los KPI).

Secciones mínimas: propósito, audiencia, catálogo de pantallas, KPI por pantalla, filtros, drill-down, reglas de presentación, control de acceso, pendientes y validación.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill contribuye a linajes de BI que dependen de línea base de negocio (TRM, BR, IMD) desde `business-knowledge`. Si continúa sin esas líneas base `stable`, heredar `x-condition: waived-upstream` en sus entregables.

## Restricciones
- Toda visualización referencia un KPI o métrica del catálogo; no se crean métricas sin definición.
- No diseñar un dashboard sin audiencia identificada en el BIC.
- No publicar en ninguna herramienta BI.
