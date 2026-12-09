---
type: US
id: "RCP-NNN-US-NNN"   # RCP-NNN del RCP de origen; asignar con scripts/us_ids.py next --rcp; global y no reutilizable
title: "User Story — <alcance>"
description: "<Descripción concreta del artefacto>"
version: "0.1.0"
status: draft          # draft mientras haya bloqueos o preguntas abiertas; ready solo sin bloqueos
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
related: []            # incluye TODAS las dependencias «Depende de» y los documentos citados por ID
---

# User Story

## Historia de usuario

<Rol concreto, objetivo observable y beneficio. Enlazar los documentos OKF citados: [BR-001](ruta/relativa/BR-001.md).>

## Reglas y precondiciones

**Definiciones:**
- <término>: <definición exacta, sin palabras ambiguas>.

**Preguntas abiertas:**
- <ID-pregunta>: <pregunta> — owner: <team:responsable o human:…> — bloquea: <CA-n | no bloquea>.

- <Regla o precondición sustentada en fuentes, con enlace al documento OKF que la define.>

## Criterios de aceptación

- **CA-1.** Dado <precondición con datos concretos>, cuando <acción única>, entonces <salida observable: campo, estado, mensaje o código>.
- **CA-2.** Dado <caso de error>, cuando <acción>, entonces <salida observable>.
- **CA-3.** Dado <caso límite: vacío, retirado, cerrado sin aprobar…>, cuando <acción>, entonces <salida observable o pregunta abierta referenciada>.

## Dependencias y trazabilidad

- **Depende de:** <RCP-NNN-US-NNN, …> o «ninguna».
- **Relacionada con:** <RCP-NNN-US-NNN, …> (sin dependencia de orden).
- **Trazada a:** [<ID-DOC>](ruta/relativa/<ID-DOC>.md), …

**Evidencia (no es criterio):**
- <resultado de prueba o validación con su fuente y su alcance, p. ej. «E3, sintético: 3 de 3»>.
