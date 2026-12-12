# Postman Test Automation Plugin

Automatización funcional de APIs HTTP mediante Postman Collection v2.1 y Newman, organizada según el principio **Functionality-Centric Test Management (FCTM)**. Este plugin construye, preserva y evoluciona el patrimonio de pruebas funcionales automatizadas por funcionalidad de microservicio, vinculando Funcionalidades (FDT), User Stories (US), Acceptance Criteria (AC) y Test Cases (TC) en un DAG de gates gobernados (G0–G6) con coordinación Human-in-the-Loop (HIL).

## Estado

**Versión:** 0.1.0 (MVP 1 Foundation)

**Rama autorizada:** `feature/postman-test-automation`

## Roadmap de MVPs

| MVP | Hito | Entregables |
|---|---|---|
| **MVP 1** | Foundation | Orquestador, contratos de gates (G0–G6), Task 01–02 (análisis de impacto, diseño de colecciones) |
| **MVP 2** | Test Automation | Task 03–05 (datos, fases, revisión independiente), Assertions con oráculos |
| **MVP 3** | Execution Engineering | Task 06 (Newman), GitLab CI/CD, Allure, Metrics Collector, recuperación de residuos |
| **MVP 4** | Marketplace Integration | Inventario del skill existente, extracción compatible, paridad, retiro gobernado |

## Inicio Rápido

1. Leer `DOCUMENTACION.md` para entender la arquitectura FCTM, gates y contratos.
2. Revisar la especificación aprobada en `C:\Users\ilver\Downloads\postman-test-automation-spec-v0.1.0.md` (secciones 1–9).
3. Invocar el orquestador con alcance, producto, microservicio, modo (Greenfield/Brownfield/Evolution/Regression), FDT, OpenAPI, QTD y TC aprobados.
4. El orquestador valida G0, construye un DAG sin ciclos (T01–T06), y registra decisiones HIL en `gate-register.yaml`.

## Validadores

```bash
python plugins/postman-test-automation/scripts/validate_okf.py <documento.md>
python plugins/postman-test-automation/scripts/validate_collection.py <postman.json>
python plugins/postman-test-automation/scripts/validate_pathmap.py
python -m pytest plugins/postman-test-automation/tests/ -v
```

## Estándar OKF-001

Copia de `plugins/STD-OKF-001-v0.4.0-stable.md` en `standards/`. Ningún cambio local permitido; propagación solo tras análisis de impacto y aprobación humana.

## Enlaces

- **DOCUMENTACION.md:** Referencia técnica completa (OKF-001, gates, ejemplos)
- **OUTPUT-PATH-POLICY.md:** Rutas de salida y nomenclatura de artefactos
- **VALIDATION.md:** Guía de validadores
- **CHANGELOG.md:** Historial de cambios (Keep a Changelog)

---

**Autor:** COMSATEL | **Especificación:** `postman-test-automation-spec-v0.1.0.md`
