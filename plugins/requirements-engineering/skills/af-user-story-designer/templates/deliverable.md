---
type: US
id: "RCP-NNN-US-NNN"   # RCP-NNN del RCP de origen; asignar con scripts/us_ids.py next --rcp; global y no reutilizable
title: "User Story — <alcance>"
description: "<Descripción concreta del artefacto>"
version: "0.1.0"
status: draft
owner: "<team:responsable>"
classification: internal
tags: [requirements, <producto>]
product: "<PRODUCTO>"   # opcional; código del producto en MAYÚSCULAS; metadato, no forma parte del ID
# legacy_id: "HU-NN-NN"   # solo si la historia ya tenía otro identificador
pack: requirements-engineering
skill: af-user-story-designer
generated:
  by: "af-user-story-designer/0.5.0"
  at: "<ISO-8601-CON-ZONA>"
sources:
  - id: "<ID-FUENTE>"
    resource: "<RUTA-O-URI-REAL>"
    title: "<TÍTULO-DE-LA-FUENTE>"
related: []
---

# User Story

## Historia de usuario

<Contenido sustentado en fuentes, sin inventar evidencia.>

## Objetos de negocio e información cubierta

Objetos del IMD aprobado (`business/information-model/IMD-NNN`, sección 4) que la historia toca. Información en lenguaje de negocio: sin tablas, tipos ni claves. Si una celda no tiene respaldo en fuentes, escribir `Pregunta: PR-NN` o `No aplica: <motivo con fuente>`.

| Objeto de negocio (IMD) | Información de entrada | Información de salida | Fuente | Criterios que la cubren |
| :--- | :--- | :--- | :--- | :--- |
| <Concepto del IMD, con su ID IMD> | <Qué información sobre el objeto captura, recibe o modifica la historia, y quién la aporta> | <Qué información sobre el objeto muestra, entrega, notifica o registra la historia> | <BR-NNN, IMD-NNN o PR-NN> | <CA-NN, CA-NN> |

## Reglas y precondiciones

<Contenido sustentado en fuentes, sin inventar evidencia.>

## Criterios de aceptación

Numerar cada criterio (`CA-NN`, Given/When/Then). Cada fila de la tabla anterior con entrada o salida debe citar al menos un criterio.

<Contenido sustentado en fuentes, sin inventar evidencia.>

## Dependencias y trazabilidad

<Contenido sustentado en fuentes, sin inventar evidencia.>

