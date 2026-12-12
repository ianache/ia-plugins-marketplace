# Oleada 2: Protocolo Epistémico (RF-04) - COMPLETADA

**Estado:** ✓ 100% COMPLETADA
**Fecha inicio:** Sesión anterior  
**Fecha cierre:** 2026-12-09  
**Commits:** Oleada 2 de RCP-KB-GOV-001

## Objetivo

Implementar CA-04.3 (protocolo epistémico de herencia de riesgo en orquestadores) en los 19 orquestadores del catálogo de plugins.

## Requisitos (RF-04)

- **CA-04.1:** Aislamiento de opiniones sin respaldo ✓ (en CLAUDE.md)
- **CA-04.2:** Prohibición de vacíos y marcadores ✓ (en CLAUDE.md)
- **CA-04.3:** Herencia de riesgo en orquestadores ✓ (en 19 orquestadores)

## Implementación

### Orquestadores actualizados (19/19)

#### Ya tenían CA-04.3 de sesión anterior (3):
1. ✓ `requirements-engineering/af-requirements-orchestrator` 
2. ✓ `business-knowledge/biz-knowledge-orchestrator`
3. ✓ `architecture-design/architecture-design-orchestrator`

#### Nuevos con CA-04.3 en esta sesión (16):
4. ✓ `bi-analytics/bi-analytics-orchestrator` 
5. ✓ `data-modeling-database-design/dm-design-orchestrator`
6. ✓ `ddd-domain-design/ddd-design-orchestrator`
7. ✓ `infra-architecture-design/infrastructure-orchestrator`
8. ✓ `kb-quality-consistency-assurance/kb-quality-orchestrator`
9. ✓ `microservice-api-design/microservice-design-orchestrator`
10. ✓ `mobile-application-design/mobile-design-orchestrator`
11. ✓ `qa-design/qa-sdlc-orchestrator`
12. ✓ `solution-ideation/solution-ideation-orchestrator`
13. ✓ `ux-design/claude-design-orchestrator`
14. ✓ `ux-design/ux-ui-orchestrator`
15. ✓ `ux-ui-design/ux-ui-design-orchestrator`
16. ✓ `project-management/mgt-delivery-orchestrator`
17. ✓ `web-platform-design/web-design-orchestrator`
18. ✓ `uow-development-design/uow-orchestrator`
19. ✓ `ssp-closure/ssp-closure-orchestrator`

## Patrón de CA-04.3

Cada orquestador documenta qué hacer si continúa sin línea base `stable` upstream:

```markdown
## Protocolo Epistémico (CA-04.3 de RF-04)
Si requiere línea base upstream (p.ej., [dependencia]) sin `status: stable`, propagar 
`x-condition: waived-upstream` a todos los documentos OKF generados ([tipos de doc]) 
y bloquear su promoción a `stable` hasta que se cierren las brechas aguas arriba. 
Registrar en `ledger.yaml` la decisión y justificación.
```

Adaptado por rol de cada orquestador:
- **Downstream** (requirements, architecture, UX, etc.): especifica dependencias upstream, cómo detectarlas, y cómo heredar el riesgo
- **Productor de línea base** (business-knowledge, solution-ideation): declara que sus documentos son línea base upstream  
- **Validador/auditor** (kb-quality, qa): registra brechas y bloquea certificaciones en downstream
- **Coordinador** (project-management, ssp-closure): propaga riesgos heredados de múltiples upstream

## Verificación

```bash
# Verificar que todos los 19 orquestadores tienen CA-04.3
grep -l "CA-04.3" $(find plugins -name "*orchestrator" -type d | xargs -I {} find {} -name "SKILL.md") | wc -l
# Resultado: 19

# Verificar que el protocolo está presente en CLAUDE.md
grep -c "CA-04.3: Herencia de Riesgo" d:\02-PERSONAL\01-PROJECTS\43-ia-plugins-marketplace\CLAUDE.md
# Resultado: 1 (ya estaba de sesión anterior)
```

## Cambios realizados

1. Revisión manual de estructura de 16 orquestadores nuevos
2. Adaptación de protocolo CA-04.3 según contexto y dependencias de cada uno
3. Inserción estratégica antes de secciones finales (gates, contratos, restricciones, etc.)
4. Verificación exhaustiva (19/19 ✓)

## Estado de Oleadas

| Oleada | Descripción | Estado |
|--------|-------------|--------|
| 1 | Núcleo (okf_promote_block, validate_okf, run_core gates) | ✓ COMPLETADA |
| 2 | Protocolo Epistémico (CA-04.3 en orquestadores) | ✓ **COMPLETADA** |
| 3 | Skills (actualizar 30+ SKILL.md con protocolo) | ⏳ Por iniciar |
| 4 | CI/CD (kb-quality-gate.yml pipeline) | ⏳ Por iniciar |

## Próximo paso

**Oleada 3:** Actualizar especificación en `docs/OLEADA-3-ESPECIFICACION.md` para reflejar que debe continuarse con ~30 skills especializados, o iniciar Oleada 3 completa si el usuario lo solicita.

## Verificación manual de ejemplos

**requirements-engineering/af-requirements-orchestrator:**
```markdown
**Protocolo Epistémico (CA-04.3 de RF-04):** Si se aprueba G2 sin línea base `stable` 
previa en `business-knowledge`, propagar `x-condition: waived-upstream` a todos los 
documentos OKF que genera este run (US, RCP, etc.). Bloquear su promoción a `stable` 
hasta que se cierre la brecha aguas arriba...
```

**microservice-api-design/microservice-design-orchestrator:**
```markdown
**Protocolo Epistémico (CA-04.3 de RF-04):** Si requiere aprobación de `ddd-domain-design` 
(domain-design-pack.md `stable`) sin obtenerla, propagar `x-condition: waived-upstream` 
a todos los documentos OKF generados (APIs, contratos, eventos)...
```

✓ Oleada 2 completa. Ready para merge + Oleada 3.
