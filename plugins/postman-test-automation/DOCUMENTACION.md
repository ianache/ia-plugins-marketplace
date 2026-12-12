# Documentación Técnica — Postman Test Automation

## Propósito

Automatización funcional FCTM con Postman/Newman: orquestación end-to-end de test design a ejecución.

## Arquitectura

DAG de 7 skills: 1 orquestador (T0) + 6 task skills (T01–T06), 7 gates (G0–G6).

```
G0 → T01 → G1 → T02 → G2 ─┐
              └→ T03 → G3 ─┴→ T04 → G4 → T05 → G5 → T06 → G6
```

## Modos de Operación

- **Greenfield**: Nueva automatización desde cero
- **Brownfield**: Ingerir colección existente
- **Evolution**: Extender automación vigente
- **Regression**: Re-ejecutar tras cambios

## OKF-001 Standard

Todos los documentos deben cumplir STD-OKF-001-v0.4.0-stable.md.

Consulta standards/STD-OKF-001-v0.4.0-stable.md para detalles.
