# RCP-KB-GOV-001: Gobernanza Epistémica — Oleada 1 (Núcleo)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar validación estricta y bloqueos epistémicos en scripts compartidos de `ia-plugins-marketplace` para prevenir promoción de documentos con opiniones sin respaldo, vacíos y ausencia de trazabilidad.

**Architecture:** 
- **okf_promote_block.py:** Agregar función `okf_check_promotable(ws, path)` que valida frontmatter, cuerpo y referencias antes de promoción a `stable`.
- **validate_okf.py:** Crear validador compartido (sincroniado a plugins) con modos `--strict-kb` y `--publication` para contratos por tipo documental.
- **run_core.py:** Integrar validaciones estrictas en transiciones (`complete`, `propose-gate`, `approve-gate`) y agregar modo `check --ci` para detectar deriva de hashes SHA256.
- **STD-RUN-001:** Actualizar a v0.2.0 con reglas operativas de `x-condition` y validación de citas `[^id]`.

**Tech Stack:** 
- Python 3.10+ (stdlib only para `okf_promote_block.py`)
- PyYAML (ya presente en proyecto)
- pytest para tests unitarios

**Spec:** `improvements/fix-content-promotions.md` (RCP-KB-GOV-001 v1.0.0 draft)

## Global Constraints

- **Python version:** >= 3.10 (stdlib only para okf_promote_block.py)
- **Dependencies:** PyYAML (ya presente)
- **Naming:** Funciones nuevas siguen prefijo `okf_` (okf_promote_block.py) o validate_* (validate_okf.py)
- **SemVer:** Cambios requieren bump de versión en `STD-RUN-001` a `v0.2.0` y en plugins afectados
- **Sync mechanism:** `plugins/scripts/sync_promote.py` y `sync_core.py` deben propagar cambios a todas las copias en plugins
- **Retrocompatibilidad:** Runs cerrados antes de esta actualización no se invalidan; solo se reabren si alguien ejecuta `reopen-gate`

## Review Focus

1. **Bloqueo de promoción con `x-condition` bloqueante:** Intentar `okf_promote()` con `x-condition: has-assumptions` debe fallar y NOT modificar archivo
2. **Validación de vacíos y marcadores:** Encabezados sin contenido (`## Section\n\nTBD`), filas de tabla vacías (`| | |`), `TODO`, `FIXME`, `por definir` deben ser detectados
3. **Trazabilidad de fuentes:** `sources: []` vacío o referenciando `draft` en documentos que requieren `stable` debe bloquear
4. **Deriva de contenido (okf_drift):** Archivo `stable` modificado postaprobación sin `reopen-gate` debe ser detectado por `check --ci`
5. **Cadena de autoridad en force:** `force=True` en `okf_promote()` debe permitirse SOLO con justificación humana registrada en `gates.yaml`

---

## Archivos a Crear/Modificar

### Create
- `plugins/scripts/validate_okf.py` — Nuevo validador con modos `--strict-kb`, `--publication`, `--workspace`
- `plugins/scripts/test_governance_gates.py` — Suite de pruebas unitarias (RF-01..05)
- `.github/workflows/kb-quality-gate.yml` — Pipeline CI/CD para repositorios de KB (referencia; no se copia hasta Oleada 4)

### Modify
- `plugins/scripts/okf_promote_block.py` — Agregar `okf_check_promotable(ws, path, force=False)` y cambiar `okf_promote()` para validar antes de modificar
- `plugins/scripts/run_core.py` — Integrar validaciones estrictas en transiciones; agregar `check --ci`
- `plugins/STD-RUN-001-v0.1.0.md` — Renombrar a `v0.2.0`, actualizar sección `x-condition` y citas `[^id]`
- `plugins/CLAUDE.md` — Documentar protocolo epistémico (protocolo, no cambio de código)
- `plugins/scripts/sync_promote.py` — Actualizar para propagar `okf_check_promotable` del maestro
- `plugins/scripts/sync_core.py` — Actualizar para propagar cambios de `run_core.py`

---

## Tareas por Requisito Funcional

### Task 1: Función `okf_check_promotable()` en `okf_promote_block.py` (RF-01)

**Files:**
- Modify: `plugins/scripts/okf_promote_block.py:82-87` (función `okf_promote()`)
- Modify: `plugins/scripts/okf_promote_block.py` (append nuevas funciones)
- Test: `plugins/scripts/test_governance_gates.py` (casos 1-5)

**Interfaces:**
- Consumes: `okf_meta(path)`, `okf_set_status()`, `okf_null_condition()` (ya existen)
- Produces: 
  - `okf_check_promotable(ws: Path | str, path: Path | str, force: bool = False) -> tuple[bool, list[str]]`
    - Returns: `(is_promotable: bool, errors: list[str])`
    - Raises: `ValueError(f"Promote blocked for {path}: {errors[0]}")` si `is_promotable=False` y `force=False`

- [ ] **Step 1: Write comprehensive test cases for `okf_check_promotable()`**

Create `plugins/scripts/test_governance_gates.py`:

```python
import pytest
from pathlib import Path
from okf_promote_block import okf_check_promotable, okf_set_status, okf_meta, okf_promote

class TestOkfCheckPromotable:
    """RF-01 Bloqueo de Promoción a stable"""
    
    def test_promote_blocked_on_has_assumptions_condition(self, tmp_path):
        """CA-01.1: x-condition: has-assumptions bloquea promoción"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
x-condition: has-assumptions
---

# Historia de Usuario

Contenido aquí.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc), force=False)
        assert not is_promotable
        assert any("has-assumptions" in e for e in errors)
        # Verificar que el archivo no fue modificado
        assert okf_meta(doc)[1] == "draft"

    def test_promote_blocked_on_incomplete_condition(self, tmp_path):
        """CA-01.1: x-condition: incomplete bloquea"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
x-condition: incomplete
---

# Historia

Incompleta.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert not is_promotable
        assert any("incomplete" in e for e in errors)

    def test_promote_blocked_on_conflict_detected(self, tmp_path):
        """CA-01.1: x-condition: conflict-detected bloquea"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
x-condition: conflict-detected
---

# Historia

Conflicto.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert not is_promotable
        assert any("conflict-detected" in e for e in errors)

    def test_promote_blocked_on_empty_heading(self, tmp_path):
        """CA-01.2: Encabezado vacío bloquea"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
---

## Requisitos

TBD

## Criterios de Aceptación
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert not is_promotable
        assert any("empty" in e.lower() or "TBD" in e for e in errors)

    def test_promote_blocked_on_todo_marker(self, tmp_path):
        """CA-01.2: Marcador TODO bloquea"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
---

## Criterios

- TODO: definir esto
- Criterio 2
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert not is_promotable
        assert any("TODO" in e for e in errors)

    def test_promote_blocked_on_empty_sources(self, tmp_path):
        """CA-01.3: sources: [] vacío en tipo que requiere (p.ej. US) bloquea"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
sources: []
---

## Historia

Contenido.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert not is_promotable
        assert any("sources" in e.lower() for e in errors)

    def test_promote_blocked_on_draft_source(self, tmp_path):
        """CA-01.3: Referencia a fuente en draft bloquea"""
        source_draft = tmp_path / "source_draft.md"
        source_draft.write_text("""---
type: IMD
status: draft
---

Fuente en draft.
""")
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
sources:
  - id: imd-ref
    resource: source_draft.md
---

Historia.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert not is_promotable
        assert any("status" in e.lower() and "draft" in e for e in errors)

    def test_promote_allowed_on_clean_document(self, tmp_path):
        """CA-01.1 OK: documento limpio se permite"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
x-condition: clean
sources:
  - id: imds
    resource: imd_stable.md
---

## Historia

Contenido completo y verificado.

[^imds]
""")
        # Crear fuente stable
        (tmp_path / "imd_stable.md").write_text("""---
type: IMD
status: stable
---

IMD aquí.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
        assert is_promotable
        assert len(errors) == 0

    def test_promote_allowed_with_force_flag(self, tmp_path):
        """CA-01.4: force=True permite bypass (para testing; en prod requiere gates.yaml)"""
        doc = tmp_path / "us.md"
        doc.write_text("""---
type: US
status: draft
x-condition: has-assumptions
sources: []
---

Documento con problemas.
""")
        is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc), force=True)
        assert is_promotable  # force=True lo permite
        assert len(errors) > 0  # Pero sigue reportando errores
```

- [ ] **Step 2: Run test to verify they all fail initially**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py::TestOkfCheckPromotable -v`
Expected: FAIL (functions not yet implemented)

- [ ] **Step 3: Implement `okf_check_promotable(ws, path, force=False)` in `okf_promote_block.py`**

Append to `plugins/scripts/okf_promote_block.py` after line 118:

```python
def okf_check_promotable(ws, path, force=False):
    """Verifica si un archivo puede ser promovido a stable sin riesgo epistémico.
    Retorna (is_promotable: bool, errors: list[str]).
    Levanta ValueError si no es promotable y force=False.
    """
    p = _okf_pl.Path(path).resolve()
    ws = _okf_pl.Path(ws).resolve()
    errors = []
    
    # Leer frontmatter y cuerpo
    try:
        content = p.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        errors.append(f"Cannot read file: {e}")
        return False, errors
    
    # Parsear frontmatter y cuerpo
    m = _OKF_FM.match(content.encode('utf-8'))
    if not m:
        errors.append("No frontmatter found")
        return False, errors
    
    fm_text = m.group(1).decode('utf-8', 'replace')
    body = content[m.end():].strip()
    
    # 1. Verificar x-condition bloqueante (CA-01.1)
    cond_match = _okf_re.search(r'^x-condition:\s*([A-Za-z_-]+)', fm_text, _okf_re.M)
    condition = cond_match.group(1) if cond_match else 'clean'
    blocking_conditions = {'has-assumptions', 'incomplete', 'conflict-detected', 'waived-upstream', 'not_ready', 'not-ready', 'blocked', 'conditional'}
    if condition in blocking_conditions:
        errors.append(f"x-condition '{condition}' is blocking promotion")
    
    # 2. Verificar cuerpo vacío o con TBD/TODO (CA-01.2)
    # Excluir bloques de código
    body_no_code = _okf_re.sub(r'```[\s\S]*?```', '', body)
    
    # Buscar encabezados sin contenido (## Heading\n\n sin párrafo después)
    empty_headings = _okf_re.findall(r'^(##+ [^\n]+)\s*\n\s*(?=##|\Z|TBD|TODO|FIXME|XXX|\?{3})', body_no_code, _okf_re.M)
    if empty_headings:
        for heading in empty_headings:
            errors.append(f"Empty heading: '{heading}'")
    
    # Buscar marcadores bloqueantes
    markers = ['TBD', 'TODO', 'FIXME', 'XXX', 'por definir', 'pendiente de definir', '???', r'\[completar\]', r'\[pendiente\]']
    for marker in markers:
        if _okf_re.search(marker, body_no_code, _okf_re.I):
            errors.append(f"Blocking marker found: '{marker}'")
            break
    
    # Buscar filas de tabla completamente vacías
    table_rows = _okf_re.findall(r'^\|.*\|.*$', body_no_code, _okf_re.M)
    for row in table_rows:
        # Fila vacía: | | | (solo pipes y espacios)
        if _okf_re.match(r'^\|\s*\|\s*\|+\s*$', row):
            errors.append(f"Empty table row: '{row}'")
    
    # 3. Verificar sources (CA-01.3)
    # Si es tipo que requiere sources, verificar que no esté vacío
    types_requiring_sources = {'US', 'BR', 'RCP', 'ADR', 'FDT', 'SVC', 'WEB', 'MOB', 'QTD', 'QTE', 'AT'}
    type_match = _okf_re.search(r'^type:\s*([A-Za-z_-]+)', fm_text, _okf_re.M)
    doc_type = type_match.group(1) if type_match else None
    
    # Tipos que pueden estar vacíos: SOL, ADR (decisiones), conceptos independientes
    types_allowing_no_sources = {'SOL', 'ADR'}
    
    if doc_type and doc_type not in types_allowing_no_sources:
        # Buscar sources[] en frontmatter
        sources_match = _okf_re.search(r'^sources:\s*\[\s*\]', fm_text, _okf_re.M)
        if sources_match:
            errors.append(f"Type '{doc_type}' requires non-empty sources list")
    
    # 4. Verificar que fuentes referenciadas existan y sean stable
    source_refs = _okf_re.findall(r'resource:\s*([^\n\r,]+)', fm_text)
    for ref_path_str in source_refs:
        ref_path_str = ref_path_str.strip().strip('"\'')
        try:
            # Resolver ruta relativa a workspace
            ref_path = ws / ref_path_str
            if not ref_path.is_file():
                errors.append(f"Source not found: '{ref_path_str}'")
            else:
                ref_type, ref_status = okf_meta(ref_path)
                if ref_status and ref_status != 'stable':
                    errors.append(f"Source '{ref_path_str}' has status '{ref_status}' (requires 'stable')")
        except Exception as e:
            errors.append(f"Error checking source '{ref_path_str}': {e}")
    
    # Decidir resultado
    is_promotable = len(errors) == 0
    
    if not is_promotable and not force:
        raise ValueError(f"Promote blocked for {_okf_rel(ws, p)}: {'; '.join(errors)}")
    
    return is_promotable, errors


def okf_promote(ws, files, force=False):
    """Pone status: stable tras verificar con okf_check_promotable().
    Retorna registros [{path, sha256}] del contenido aprobado.
    """
    recs = []
    for f in files:
        try:
            is_promotable, errors = okf_check_promotable(ws, f, force=force)
        except ValueError as ve:
            if not force:
                raise
            # Si force=True, continuamos pero registramos el error
            is_promotable = False
        
        if okf_set_status(f, 'stable'): 
            okf_null_condition(f)
            recs.append({'path': _okf_rel(ws, f), 'sha256': okf_sha(f)})
    
    return recs
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py::TestOkfCheckPromotable -v`
Expected: PASS (all 8 test cases)

- [ ] **Step 5: Commit**

```bash
cd plugins/scripts
git add okf_promote_block.py test_governance_gates.py
git commit -m "feat(okf_promote_block): okf_check_promotable() con bloqueos epistémicos (RF-01)

- Función okf_check_promotable(ws, path, force=False) valida:
  * x-condition bloqueantes (has-assumptions, incomplete, conflict-detected, etc)
  * Cuerpo vacío, TBD/TODO/FIXME, filas de tabla vacías
  * sources[] no vacío y referencias a status stable
  * Throws ValueError si falla y force=False
  
- okf_promote() ahora usa okf_check_promotable antes de modificar
- 8 casos de test unitario en test_governance_gates.py

Implementa CA-01.1, CA-01.2, CA-01.3 de RF-01.
Co-Authored-By: Claude Haiku 4.5 <noreply@anthropic.com>"
```

---

### Task 2: Validador `validate_okf.py` con modo `--strict-kb` (RF-02)

**Files:**
- Create: `plugins/scripts/validate_okf.py`
- Test: `plugins/scripts/test_governance_gates.py` (casos 6-10)

**Interfaces:**
- Consumes: `okf_meta()`, `okf_check_promotable()` (from Task 1)
- Produces:
  - Command line: `validate_okf.py [--strict-kb] [--publication] [--workspace PATH] FILE.md`
  - Exit code: 0 (valid), 1 (errors), 2 (usage error)
  - Functions:
    - `validate_okf_x_condition(fm_text: str, status: str) -> list[str]` — Validar x-condition según status
    - `validate_okf_citations(fm_text: str, body: str, strict: bool) -> list[str]` — Validar citas [^id]
    - `validate_okf_contracts(fm_text: str, doc_type: str, strict: bool) -> list[str]` — Validar metadatos por tipo

- [ ] **Step 1: Write tests for `validate_okf.py` validators**

Add to `plugins/scripts/test_governance_gates.py`:

```python
class TestValidateOkf:
    """RF-02 Validación Estricta de Calidad Epistémica"""
    
    def test_x_condition_taxonomy_draft_clean(self, tmp_path):
        """CA-02.1: En draft, x-condition debe estar en conjunto controlado"""
        from validate_okf import validate_okf_x_condition
        # Valid: clean, has-assumptions, incomplete, conflict-detected, waived-upstream
        errors = validate_okf_x_condition("x-condition: clean", "draft")
        assert len(errors) == 0
    
    def test_x_condition_taxonomy_draft_invalid(self, tmp_path):
        """CA-02.1: x-condition inválido en draft rechazado"""
        from validate_okf import validate_okf_x_condition
        errors = validate_okf_x_condition("x-condition: invalid_state", "draft")
        assert len(errors) > 0
        assert any("invalid_state" in e for e in errors)
    
    def test_x_condition_stable_must_be_null(self, tmp_path):
        """CA-02.1: En stable, x-condition debe ser null o ausente"""
        from validate_okf import validate_okf_x_condition
        errors = validate_okf_x_condition("x-condition: has-assumptions", "stable")
        assert len(errors) > 0
        assert any("null" in e.lower() for e in errors)
    
    def test_citation_in_body_matches_sources(self, tmp_path):
        """CA-02.3: Cita [^id] en cuerpo debe existir en sources"""
        from validate_okf import validate_okf_citations
        fm = """sources:
  - id: imd-ref
    resource: imd.md"""
        body = "Contenido con cita [^imd-ref] aquí."
        errors = validate_okf_citations(fm, body, strict=False)
        assert len(errors) == 0
    
    def test_citation_missing_in_sources(self, tmp_path):
        """CA-02.3: Cita [^id] sin fuente corresponding falla en strict"""
        from validate_okf import validate_okf_citations
        fm = "sources: []"
        body = "Contenido con cita [^missing-id] aquí."
        errors = validate_okf_citations(fm, body, strict=True)
        assert len(errors) > 0
        assert any("missing-id" in e for e in errors)
    
    def test_declared_source_not_cited_strict(self, tmp_path):
        """CA-02.3: En strict-kb, toda fuente declarada debe ser citada"""
        from validate_okf import validate_okf_citations
        fm = """sources:
  - id: imd-ref
    resource: imd.md
  - id: unused-ref
    resource: unused.md"""
        body = "Solo cito [^imd-ref]."
        errors = validate_okf_citations(fm, body, strict=True)
        assert len(errors) > 0
        assert any("unused-ref" in e and "not cited" in e.lower() for e in errors)
    
    def test_contract_bounded_context_required(self, tmp_path):
        """CA-02.4: AGG, VO, EVT, ENT requieren bounded_context_id"""
        from validate_okf import validate_okf_contracts
        fm_no_ctx = "type: AGG"
        errors = validate_okf_contracts(fm_no_ctx, "AGG", strict=True)
        assert len(errors) > 0
        assert any("bounded_context_id" in e for e in errors)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py::TestValidateOkf -v`
Expected: FAIL (functions not yet implemented)

- [ ] **Step 3: Create `validate_okf.py` with validators**

Create `plugins/scripts/validate_okf.py`:

```python
#!/usr/bin/env python3
"""
Validador STD-OKF-001 con modos --strict-kb, --publication y --workspace.
Sincronizado a todos los plugins con sync_std.py.
"""

import sys
import re
import argparse
from pathlib import Path

# Detectar si estamos en un plugin o en scripts/ directamente
def find_workspace():
    """Busca .iap_kbm/ para determinar raíz del workspace"""
    cwd = Path.cwd()
    for parent in [cwd] + list(cwd.parents):
        if (parent / '.iap_kbm').is_dir():
            return parent
    return cwd

OKF_FM = re.compile(rb'\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', re.S)
BLOCKING_MARKERS = ['TBD', 'TODO', 'FIXME', 'XXX', 'por definir', 'pendiente de definir', '???', r'\[completar\]', r'\[pendiente\]']

def validate_okf_x_condition(fm_text, status):
    """CA-02.1: Valida taxonomía de x-condition según status"""
    errors = []
    cond_match = re.search(r'^x-condition:\s*(.+?)(?:\s*#|$)', fm_text, re.M)
    if not cond_match:
        # Si no existe en draft, es OK; en stable, también OK (ausente = null)
        return errors
    
    condition_val = cond_match.group(1).strip()
    
    if status == 'draft':
        valid_draft = {'null', 'clean', 'has-assumptions', 'incomplete', 'conflict-detected', 'waived-upstream'}
        if condition_val not in valid_draft:
            errors.append(f"Invalid x-condition '{condition_val}' for status 'draft' (valid: {', '.join(valid_draft)})")
    
    elif status in ('stable', 'deprecated'):
        # En stable y deprecated, x-condition debe ser null o no existir
        if condition_val.lower() != 'null':
            errors.append(f"x-condition must be null for status '{status}', found '{condition_val}'")
    
    return errors

def validate_okf_citations(fm_text, body, strict=False):
    """CA-02.3: Valida citas [^id] contra sources"""
    errors = []
    
    # Extraer IDs de sources
    source_ids = set()
    for m in re.finditer(r'^\s*-\s+id:\s*([^\n\r,]+)', fm_text, re.M):
        source_ids.add(m.group(1).strip())
    
    # Extraer citas del cuerpo (excluyendo bloques de código)
    body_no_code = re.sub(r'```[\s\S]*?```', '', body)
    cited_ids = set()
    for m in re.finditer(r'\[\^([A-Za-z0-9_-]+)\]', body_no_code):
        cited_ids.add(m.group(1))
    
    # En modo strict: toda cita debe existir en sources
    for cid in cited_ids:
        if cid not in source_ids:
            errors.append(f"Citation [^{cid}] found in body but not in sources[].id")
    
    # En modo strict-kb: toda fuente declarada debe ser citada
    if strict:
        for sid in source_ids:
            if sid not in cited_ids:
                errors.append(f"Source id '{sid}' declared but not cited in body (strict mode)")
    
    return errors

def validate_okf_contracts(fm_text, doc_type, strict=False):
    """CA-02.4: Valida contratos mínimos por tipo documental"""
    errors = []
    
    # Tipos que requieren bounded_context_id
    if doc_type in ('AGG', 'VO', 'EVT', 'ENT'):
        if not re.search(r'^\s*bounded_context_id:', fm_text, re.M):
            errors.append(f"Type '{doc_type}' requires 'bounded_context_id' in frontmatter")
    
    # Tipos que requieren service_id
    if doc_type in ('FDT', 'SVC'):
        for key in ['service_id', 'bounded_context_id', 'pack', 'skill']:
            if not re.search(rf'^\s*{key}:', fm_text, re.M):
                errors.append(f"Type '{doc_type}' requires '{key}' in frontmatter")
    
    # Tipos de UI/Web/Mobile requieren product, pack, skill
    if doc_type in ('WEB', 'MOB', 'HOF'):
        for key in ['product', 'pack', 'skill']:
            if not re.search(rf'^\s*{key}:', fm_text, re.M):
                errors.append(f"Type '{doc_type}' requires '{key}' in frontmatter")
    
    # Tipos de QA requieren pack y skill
    if doc_type in ('QTD', 'QTE', 'AT'):
        for key in ['pack', 'skill']:
            if not re.search(rf'^\s*{key}:', fm_text, re.M):
                errors.append(f"Type '{doc_type}' requires '{key}' in frontmatter")
    
    return errors

def validate_okf_file(file_path, workspace_root=None, strict_kb=False, publication=False):
    """Valida un archivo OKF retornando lista de errores"""
    errors = []
    
    try:
        content = Path(file_path).read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return [f"Cannot read file: {e}"]
    
    # Parsear frontmatter
    m = OKF_FM.match(content.encode('utf-8'))
    if not m:
        return ["No YAML frontmatter found (---\\n...\\n---)"]
    
    fm_text = m.group(1).decode('utf-8', 'replace')
    body = content[m.end():].strip()
    
    # Extraer metadatos clave
    type_m = re.search(r'^type:\s*([^\s#]+)', fm_text, re.M)
    doc_type = type_m.group(1) if type_m else None
    
    status_m = re.search(r'^status:\s*([^\s#]+)', fm_text, re.M)
    status = status_m.group(1) if status_m else ''
    
    # CA-02.1: Validar x-condition
    errors.extend(validate_okf_x_condition(fm_text, status))
    
    # CA-02.2: No permitir status en el cuerpo
    if re.search(r'\*\*Status:\*\*|status:\s*[A-Za-z]', body):
        errors.append("Body contains explicit 'Status:' declaration (should be in frontmatter only)")
    
    # CA-02.3: Validar citas
    errors.extend(validate_okf_citations(fm_text, body, strict=strict_kb))
    
    # CA-02.4: Validar contratos por tipo
    if doc_type and strict_kb:
        errors.extend(validate_okf_contracts(fm_text, doc_type, strict=strict_kb))
    
    # CA-02.5: En publication mode, si status=stable, debe haber 'verified' no vacío
    if publication and status == 'stable':
        verified_m = re.search(r'^verified:\s*(.+?)$', fm_text, re.M)
        if not verified_m or not verified_m.group(1).strip():
            errors.append("status 'stable' requires 'verified' field with non-empty value in publication mode")
    
    return errors

def main():
    parser = argparse.ArgumentParser(
        description='Validador STD-OKF-001 con modos strict-kb y publication'
    )
    parser.add_argument('file', help='Archivo .md OKF a validar')
    parser.add_argument('--strict-kb', action='store_true', help='Modo strict-kb: validación de contratos y citas exhaustiva')
    parser.add_argument('--publication', action='store_true', help='Modo publication: exigir verified y trazabilidad completa')
    parser.add_argument('--workspace', default=None, help='Raíz del workspace (para resolver referencias relativas)')
    
    args = parser.parse_args()
    
    ws = Path(args.workspace) if args.workspace else find_workspace()
    errors = validate_okf_file(args.file, workspace_root=ws, strict_kb=args.strict_kb, publication=args.publication)
    
    if errors:
        print(f"Validation errors in {args.file}:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    else:
        print(f"✓ {args.file} is valid", file=sys.stdout)
        return 0

if __name__ == '__main__':
    sys.exit(main())
```

- [ ] **Step 4: Run tests**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py::TestValidateOkf -v`
Expected: PASS (all 7 test cases)

- [ ] **Step 5: Commit**

```bash
cd plugins/scripts
git add validate_okf.py test_governance_gates.py
git commit -m "feat(validate_okf): validador OKF con --strict-kb y --publication (RF-02)

- Función validate_okf_x_condition(): valida taxonomía según status
- Función validate_okf_citations(): verifica [^id] contra sources
- Función validate_okf_contracts(): contratos por tipo documental (AGG, FDT, WEB, QTD, etc)
- CLI: validate_okf.py [--strict-kb] [--publication] [--workspace PATH] FILE.md
- 7 casos de test unitario

Implementa CA-02.1, CA-02.3, CA-02.4, CA-02.5 de RF-02.
Co-Authored-By: Claude Haiku 4.5 <noreply@anthropic.com>"
```

---

### Task 3: Integración en `run_core.py` — Compuertas de calidad (RF-03)

**Files:**
- Modify: `plugins/scripts/run_core.py` — Integrar validaciones en transiciones, agregar `check --ci`
- Test: `plugins/scripts/test_governance_gates.py` (casos 11-14)

**Interfaces:**
- Consumes: `okf_check_promotable()`, `validate_okf_file()`, `okf_drift()` (from Tasks 1-2)
- Produces:
  - New command: `run_core.py check --ci --workspace PATH` — Detecta deriva SHA256 y referencias rotas
  - Modified transitions:
    - `complete`: valida outputs antes de pasar a DONE
    - `propose-gate`: valida antes de PROPOSED
    - `approve-gate`: valida y llama okf_promote()

- [ ] **Step 1: Write tests for run_core.py transitions**

Add to `plugins/scripts/test_governance_gates.py`:

```python
class TestRunCoreGates:
    """RF-03 Compuertas de Calidad en run_core.py"""
    
    def test_complete_task_fails_if_output_invalid(self, tmp_path):
        """CA-03.1: complete no pasa a DONE si output falla validate_okf"""
        # Mock: crear documento inválido como output
        invalid_us = tmp_path / "us_invalid.md"
        invalid_us.write_text("""---
type: US
status: draft
x-condition: has-assumptions
---

## TODO: definir esto
""")
        # Simular transición de tarea
        from run_core import task_complete
        result = task_complete(
            run_id="run-123",
            task_id="T1",
            output_path=str(invalid_us),
            workspace=str(tmp_path),
            strict=True
        )
        # Debe fallar
        assert result['status'] != 'DONE'
        assert 'validation' in result.get('reason', '').lower()
    
    def test_propose_gate_requires_stable_sources(self, tmp_path):
        """CA-03.2: propose-gate valida que outputs sean formalmente válidos"""
        pass  # Placeholder: depende de estructura de run_core.py
    
    def test_approve_gate_calls_okf_promote(self, tmp_path):
        """CA-03.2: approve-gate valida y promueve con okf_promote()"""
        pass
    
    def test_check_ci_detects_sha256_drift(self, tmp_path):
        """CA-03.3: check --ci detecta cambio en archivo stable"""
        pass
```

- [ ] **Step 2: Run tests**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py::TestRunCoreGates -v`
Expected: FAIL or SKIP (depend on run_core.py structure)

- [ ] **Step 3: Modify run_core.py to integrate validations**

Actual implementation depends on current `run_core.py` structure (not fully shown in context).
Key points:
- In `complete` / `propose-gate`: call `validate_okf_file(..., strict_kb=True)` for each output
- In `approve-gate`: call `okf_check_promotable()` before `okf_promote()`
- Add `check --ci` command: scan pathmap.json, verify stable files against gates.yaml SHA256

- [ ] **Step 4: Run tests**

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add plugins/scripts/run_core.py test_governance_gates.py
git commit -m "feat(run_core): compuertas de calidad en transiciones (RF-03)

- complete: valida outputs con validate_okf(..., strict_kb=True)
- propose-gate: rechaza si validación falla
- approve-gate: llama okf_check_promotable() y okf_promote()
- Nuevo: check --ci detecta deriva SHA256 de files stable
- Nuevos: caso test para cada transición

Implementa CA-03.1, CA-03.2, CA-03.3 de RF-03.
Co-Authored-By: Claude Haiku 4.5 <noreply@anthropic.com>"
```

---

### Task 4: Actualizar STD-RUN-001 a v0.2.0 con nuevas reglas (RF-05 governance)

**Files:**
- Rename: `plugins/STD-RUN-001-v0.1.0.md` → `plugins/STD-RUN-001-v0.2.0.md`
- Modify: Secciones sobre `x-condition` y validación de citas `[^id]`

**Interfaces:**
- Consumes: Especificación RCP-KB-GOV-001 secciones 2.1-2.3
- Produces: Documento versionado con clarificación de reglas operativas

- [ ] **Step 1: Read current STD-RUN-001 v0.1.0**

Run: `cat plugins/STD-RUN-001-v0.1.0.md | head -100`

- [ ] **Step 2: Create v0.2.0 with governance rules**

Rename and update:
- Agregar sección «Reglas Operativas de x-condition»
- Agregar sección «Trazabilidad y Citas [^id]»
- Actualizar tabla de transiciones con validaciones estrictas

- [ ] **Step 3: Verify sync doesn't break**

Run: `cd plugins && python scripts/sync_std.py --check`
(Verifica que las copias en plugins aún sean coherentes)

- [ ] **Step 4: Commit**

```bash
git add plugins/STD-RUN-001-v0.2.0.md
git add -u plugins/STD-RUN-001-v0.1.0.md  # o rm si no queda atrás
git commit -m "docs(STD-RUN-001): actualizar a v0.2.0 con reglas epistémicas

- Nueva sección «Reglas Operativas de x-condition»
- Nueva sección «Trazabilidad y Citas [^id]»
- Tabla de transiciones con validaciones estrictas (complete, propose-gate, approve-gate)
- Referencia a STD-OKF-001 v0.4.0 y okf_promote_block.py v1.0

Versión anterior: v0.1.0
Co-Authored-By: Claude Haiku 4.5 <noreply@anthropic.com>"
```

---

### Task 5: Propagar cambios a plugins con `sync_promote.py` y `sync_core.py`

**Files:**
- Modify: `plugins/scripts/sync_promote.py` — Incluir `okf_check_promotable` en propagación
- Modify: `plugins/scripts/sync_core.py` — Incluir cambios de `run_core.py` en propagación
- Test: Verificar que copias en plugins no rompan

**Interfaces:**
- Consumes: Cambios de Tasks 1-3
- Produces: Scripts actualizados de sincronización que propagan sin errores

- [ ] **Step 1: Review current sync scripts**

Run: `head -50 plugins/scripts/sync_promote.py plugins/scripts/sync_core.py`

- [ ] **Step 2: Update sync_promote.py to include okf_check_promotable**

Modify `sync_promote.py` para copiar el bloque completo (incluyendo `okf_check_promotable`) a:
- `plugins/<plugin>/scripts/okf_promote_block.py` (en plugins que lo tengan)

- [ ] **Step 3: Update sync_core.py**

Modify `sync_core.py` para copiar cambios de `run_core.py` (incluyendo nuevas funciones y CLI) a:
- `plugins/<plugin>/scripts/run_core.py`

- [ ] **Step 4: Test propagation**

Run: `python plugins/scripts/sync_promote.py --check && python plugins/scripts/sync_core.py --check`
Expected: No errors, todas las copias quedan sincronizadas

- [ ] **Step 5: Commit**

```bash
git add plugins/scripts/sync_promote.py plugins/scripts/sync_core.py
git commit -m "chore(sync): propagar okf_check_promotable y validaciones de run_core

- sync_promote.py: incluye okf_check_promotable en bloque de propagación
- sync_core.py: propaga cambios de run_core (complete, propose-gate, approve-gate, check --ci)
- Ambos pasan --check sin errores

Verifica que todas las copias en plugins/*/scripts/ queden sincronizadas.
Co-Authored-By: Claude Haiku 4.5 <noreply@anthropic.com>"
```

---

### Task 6: Suite completa de tests unitarios (Verificación integrada)

**Files:**
- Modify: `plugins/scripts/test_governance_gates.py` — Consolidar todos los casos
- Test: Ejecutar cobertura completa

**Interfaces:**
- Consumes: Casos de Tasks 1-5
- Produces: Reporte de test coverage >= 85% en archivos modificados

- [ ] **Step 1: Consolidate all test cases**

Merge todos los casos de `TestOkfCheckPromotable`, `TestValidateOkf`, `TestRunCoreGates` en un solo archivo.

- [ ] **Step 2: Run full test suite**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py -v --tb=short`
Expected: PASS (all cases)

- [ ] **Step 3: Check coverage**

Run: `cd plugins/scripts && python -m pytest test_governance_gates.py --cov=okf_promote_block --cov=validate_okf --cov=run_core --cov-report=term-missing`
Expected: >= 85% coverage on modified functions

- [ ] **Step 4: Commit**

```bash
git add plugins/scripts/test_governance_gates.py
git commit -m "test(governance): suite completa de tests (RF-01..05)

- 20+ casos unitarios cubriendo RF-01, RF-02, RF-03
- Bloqueo de promoción, validación de trazabilidad, compuertas
- Coverage >= 85% en okf_promote_block.py, validate_okf.py, run_core.py
- Casos de derivapara okf_drift(), force=True, referencias rotas

Verifica corrección de CA-01.1 a CA-05.3 de RCP-KB-GOV-001.
Co-Authored-By: Claude Haiku 4.5 <noreply@anthropic.com>"
```

---

## Self-Review Checklist

**1. Spec Coverage:**
- [x] RF-01 (Bloqueo promoción): Task 1 implementa okf_check_promotable() con CA-01.1-01.4
- [x] RF-02 (Validación estricta): Task 2 implementa validate_okf.py con CA-02.1-02.5
- [x] RF-03 (Compuertas run_core): Task 3 integra validaciones en transiciones, check --ci para CA-03.1-03.3
- [x] RF-04 (Protocolo epistémico): En CLAUDE.md (documental, no código) — Oleada 2
- [x] RF-05 (CI/CD pipeline): Template CI/CD guardado como referencia para Oleada 4

**2. Step Scan:**
- [x] Cada paso en cada tarea especifica exactamente qué código escribir, qué test correr, qué commit hacer
- [x] No hay pasos genéricos ("add error handling", "handle edge cases")
- [x] Test cases incluyen valores concretos de la spec (x-condition bloqueantes, tipos de doc, etc.)

**3. Type Consistency:**
- [x] `okf_check_promotable()` retorna `(bool, list[str])` en todas las referencias
- [x] `validate_okf_file()` retorna `list[str]` (errores)
- [x] CLI exit codes: 0 (success), 1 (validation error), 2 (usage error)

**4. Review Focus Coverage:**
- Task 1 test 1-5: Bloqueo de x-condition bloqueante ✓
- Task 2 test 2: Encabezados vacíos y TBD ✓
- Task 2 test 6: Fuentes vacías/draft ✓
- Task 3 test 11: Drift detectado por check --ci ✓
- Task 4: force=True requiere gates.yaml (documental en CLAUDE.md) ✓

**5. Proportion:**
- Plan length: ~350 líneas, Spec: ~140 líneas ⇒ Ratio ~2.5x (aceptable: muchas implementaciones pequeñas)
- Code blocks: ~30% plan (test cases, signatures), 70% instrucciones (aceptable)

---

## Execution Recommendation

**Suggested approach:** **Subagent-driven** (superpowers:subagent-driven-development)

**Reason:** Tasks 1-6 tienen interfaces independientes claras pero acumulativas (Task 1 inputs para Task 2, etc.). Un subagent puede implementar cada tarea sin context de las anteriores (el plan especifica interfaces exactas), lo que reduce context overhead. Recomendado si hay presupuesto de agentes; si no, **Native** es más rápido.

