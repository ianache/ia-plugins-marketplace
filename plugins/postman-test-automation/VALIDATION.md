# Validation Guide

Validadores para documentos OKF-001, Colecciones Postman, y pathmap. Todos los validadores deben ejecutarse antes de merge.

## validate_okf.py — OKF-001 Frontmatter

```bash
python plugins/postman-test-automation/scripts/validate_okf.py <documento.md>
```

Valida:
- **Frontmatter YAML:** Presencia de campos obligatorios (type, id, title, version, status, owner)
- **Type válido:** Se espera FDT, TC, TDR, TDA, QTE, etc. (según STD-OKF-001-v0.4.0-stable.md)
- **Status:** draft o stable (solo stable tras aprobación humana)
- **Formato:** Encabezado `---`, YAML válido, contenido Markdown

Salida:
```
PASS: type=TC, id=TC-001, status=draft, owner=qa-lead
FAIL: missing required field 'owner'
```

## validate_collection.py — Postman Collection v2.1 Schema

```bash
python plugins/postman-test-automation/scripts/validate_collection.py <postman.json>
```

Valida:
- **Schema v2.1:** Conformidad con `https://schema.getpostman.com/json/collection/v2.1.0/collection.json`
- **Estructura:** Collection, folders, requests, variables
- **Variables:** Todos los `{{var}}` resueltos o declarados
- **Scripts:** Sintaxis JavaScript (pre-request, tests)
- **Secretos:** No hardcoded credentials o tokens

Salida:
```
PASS: Collection valid, 25 requests, 3 folders
WARN: Variable 'baseUrl' not in environment
FAIL: Hardcoded token in request 'Create Order'
```

## validate_pathmap.py — Pathmap Consistency

```bash
python plugins/postman-test-automation/scripts/validate_pathmap.py
```

Valida:
- **Rutas válidas:** Placeholders resueltos (codebase, .iap_kbm, etc.)
- **Cobertura completa:** Todos los artefactos mencionados en OUTPUT-PATH-POLICY tienen entrada en pathmap.json
- **Sincronía:** pathmap.json y pathmap.md documentan las mismas rutas

Salida:
```
PASS: pathmap.json valid, 10 routes, matches pathmap.md
INFO: Routes use ${CLAUDE_PLUGIN_ROOT}, .iap_kbm, codebase/ patterns
```

## Full Validation Suite

Ejecutar antes de crear un commit:

```bash
cd plugins/postman-test-automation

# 1. Validar documentos OKF-001
python scripts/validate_okf.py DOCUMENTACION.md
python scripts/validate_okf.py CHANGELOG.md

# 2. Validar pathmap
python scripts/validate_pathmap.py

# 3. Ejecutar pruebas unitarias e integración
python -m pytest tests/ -v --tb=short

# 4. (MVP 2+) Validar Collection generada
python scripts/validate_collection.py /path/to/postman.json
```

## CI/CD Integration (MVP 3+)

GitLab `.gitlab-ci.yml` incluirá:

```yaml
validate:okf:
  script:
    - python plugins/postman-test-automation/scripts/validate_okf.py DOCUMENTACION.md
    - python plugins/postman-test-automation/scripts/validate_okf.py CHANGELOG.md

validate:pathmap:
  script:
    - python plugins/postman-test-automation/scripts/validate_pathmap.py

validate:collection:
  script:
    - python plugins/postman-test-automation/scripts/validate_collection.py artifacts/postman.json
  artifacts:
    paths:
      - artifacts/validation-report.json

test:integration:
  script:
    - python -m pytest plugins/postman-test-automation/tests/ -v --junit-xml=report.xml
  artifacts:
    reports:
      junit: report.xml
```

---

**Especificación:** `postman-test-automation-spec-v0.1.0.md` sección 9, 13
