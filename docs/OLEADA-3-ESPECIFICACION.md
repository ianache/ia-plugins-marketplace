# Oleada 3: Skills Especializados - Especificación de Cambios

**Estado:** Especificación completa para implementación. Cada skill debe ser actualizado siguiendo este patrón.

## Cambios Requeridos en Cada SKILL.md Productor de OKF

### RF-04 CA-04.2: Prohibición de Vacíos en SKILL.md

**Ubicación:** Sección "Responsabilidad" o "Procedimiento" de cada SKILL.md

**Cambio:** Agregar regla obligatoria:
```markdown
**Protocolo de Emisión:** No emitir secciones vacías, TBD, TODO o `por definir`. 
Si falta información para completar una sección obligatoria de la plantilla:
1. DETENER la emisión del archivo
2. Devolver al usuario una lista PUNTUAL de preguntas bloqueantes
3. NO redactar con placeholders

Ejemplo correcto: En lugar de "## Criterios de Aceptación\n\nTBD", responder: 
"¿Cuáles son los 3 criterios de aceptación clave para esta US?"
```

### RF-04 CA-04.3: Herencia de Riesgo en Skills

**Ubicación:** Sección de dependencias/entradas del SKILL.md

**Cambio:** Para cada entrada obligatoria de tipo OKF que requiera `status: stable`:
```markdown
**Protocolo Epistémico:** Si la entrada <DOCUMENTO> está en `draft` o no es `stable`:
- Marcar documento de salida con `x-condition: waived-upstream`
- NO promocionar a `stable` hasta que la entrada sea `stable`
- Registrar en `ledger.yaml` la decisión
```

## Skills a Actualizar (Oleada 3)

### Design & UX (ux-design, ux-ui-design)
- [ ] ux-requirements-analyzer
- [ ] user-flow-designer
- [ ] ui-spec-writer
- [ ] figma-design-validator
- [ ] accessibility-reviewer
- [ ] stitch-ui-generator

### Web Platform (web-platform-design)
- [ ] web-platform-architecture-designer
- [ ] web-component-composition-designer
- [ ] web-bff-api-integration-designer
- [ ] web-development-handoff

### Mobile (mobile-application-design)
- [ ] mobile-architecture-designer
- [ ] mobile-navigation-state-designer
- [ ] mobile-api-offline-integration-designer
- [ ] mobile-development-handoff

### Domain Design (ddd-domain-design)
- [ ] ddd-domain-discovery
- [ ] ddd-bounded-context-designer
- [ ] ddd-tactical-model-designer
- [ ] ddd-domain-event-designer
- [ ] ddd-context-map-designer
- [ ] ddd-domain-contract-validator

### Microservice (microservice-api-design)
- [ ] microservice-functionality-designer
- [ ] microservice-boundary-architecture-designer
- [ ] api-integration-contract-designer
- [ ] microservice-codebase-handoff

### Data & Infrastructure
- [ ] data-modeling-database-design/*
- [ ] infra-architecture-design/* (si existe)

### QA (qa-design)
- [ ] qa-test-design
- [ ] qa-test-design-reviewer
- [ ] qa-agentic-test-engineer

## Cambios en run_core.py por Skill

**Patrón:** Cada skill, cuando genera un documento OKF:

1. **Verificar entradas:** Si alguna entrada obligatoria está en `draft`, marcar `x-condition: waived-upstream`
2. **Validar cuerpo:** Usar `validate_okf_file(..., strict_kb=True)` antes de emitir
3. **Bloquear emisión:** Si hay vacíos/TBD detectados, devolver preguntas al usuario

**Implementación:** Estos cambios se integran en cada skill's `result.yaml` generation paso a paso durante su ejecución.

## Verificación Post-Oleada 3

```bash
# Validar que todos los SKILLs tienen protocolo epistémico
grep -r "Protocolo Epistémico" plugins/*/skills/*/SKILL.md
grep -r "waived-upstream" plugins/*/skills/*/SKILL.md

# Ejecutar tests
python -m pytest plugins/scripts/test_governance_gates.py -v

# Validar sync
python plugins/scripts/sync_promote.py --check
python plugins/scripts/sync_core.py --check
```

## Notas

- CA-04.1 y CA-04.2 se verifican automáticamente con `validate_okf.py --strict-kb`
- CA-04.3 requiere que cada skill documente su protocolo en SKILL.md
- Los cambios en run_core.py para RF-03 ya están propagados (Oleada 1 CA-01.5)
- Esto es trabajo en paralelo: múltiples skills pueden actualizarse simultáneamente
