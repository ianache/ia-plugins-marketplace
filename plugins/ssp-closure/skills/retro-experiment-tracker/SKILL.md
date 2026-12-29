---
name: retro-experiment-tracker
description: Convertir acciones de mejora aprobadas en payloads de issues de GitLab y seguir sus referencias, exigiendo dueño, métrica y fecha de cierre.
metadata:
  version: "0.2.0"
  author: "COMSATEL"
  type: "specialist"
---

# Retro Experiment Tracker

## Activación y alcance

Invocar solo para acciones acordadas explícitamente durante una retrospectiva. No crea un tipo documental ni reporta resultados no medidos.

## Entradas

`project_id`, SSP, acuerdos confirmados, persona dueña, métrica y fecha de cierre anterior al siguiente SSP. GitLab project y permisos deben estar disponibles para publicar.

## Procedimiento

1. Validar los tres campos obligatorios y la evidencia del acuerdo.
2. Preparar un payload de issue por experimento en `.iap_kbm/ssp-closure/runs/<run-id>/tasks/T4/evidence/`.
3. Crear issues únicamente con autorización explícita y una integración autenticada disponible; si no, devolver payloads listos para publicación y marcar `NOT_PUBLISHED`.
4. Registrar IID/URL/estado devuelto, o motivo del bloqueo, como evidencia operativa.
5. Emitir `RETRO_TRACKER_GATE` con checks por experimento y referencias.

## Salida y gate

Payloads operativos de issues y estado (`CREATED`, `NOT_PUBLISHED`, `BLOCKED`); no son documentos OKF. `RETRO_TRACKER_GATE` queda `NOT_READY` si falta dueño, métrica, fecha válida o acuerdo.

## Protocolo Epistémico (CA-04.3 de RF-04)
Este skill coordina cierre de sprints. Si algún orquestador procede bajo `x-condition: waived-upstream`, registrar en ledger que el cierre refleja ese riesgo heredado.

## Restricciones

No modificar/cerrar issues ajenos, no publicar sin autorización, no fingir que hubo llamada a GitLab y no completar resultados antes de medir. Usar `templates/experiment-issue.md` como plantilla de payload.
