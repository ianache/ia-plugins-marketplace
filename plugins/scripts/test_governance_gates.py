#!/usr/bin/env python3
"""
Suite de pruebas unitarias para RCP-KB-GOV-001: Gobernanza Epistémica
Tests para RF-01, RF-02, RF-03
"""

import pytest
import tempfile
from pathlib import Path
import sys
import os

# Agregar el directorio actual al path para importar módulos
sys.path.insert(0, str(Path(__file__).parent))

from iap_kbm_core.okf_promote import okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift


class TestOkfCheckPromotable:
    """RF-01 Bloqueo de Promoción a stable"""

    def test_promote_blocked_on_has_assumptions_condition(self):
        """CA-01.1: x-condition: has-assumptions bloquea promoción"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\nx-condition: has-assumptions\n---\n\n# Historia\n\nContenido.")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc), force=False)
            assert "has-assumptions" in str(exc_info.value)
            assert okf_meta(doc)[1] == "draft"

    def test_promote_blocked_on_incomplete_condition(self):
        """CA-01.1: x-condition: incomplete bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
x-condition: incomplete
---

# Historia

Incompleta.
""")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "incomplete" in str(exc_info.value)

    def test_promote_blocked_on_conflict_detected(self):
        """CA-01.1: x-condition: conflict-detected bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
x-condition: conflict-detected
---

# Historia

Conflicto.
""")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "conflict-detected" in str(exc_info.value)

    def test_promote_blocked_on_empty_heading(self):
        """CA-01.2: Encabezado vacío bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("---\ntype: US\nstatus: draft\n---\n\n## Requisitos\n\nTBD\n\n## Criterios")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "TBD" in str(exc_info.value) or "marker" in str(exc_info.value).lower()

    def test_promote_blocked_on_todo_marker(self):
        """CA-01.2: Marcador TODO bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
---

## Criterios

- TODO: definir esto
- Criterio 2
""")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "TODO" in str(exc_info.value) or "marker" in str(exc_info.value).lower()

    def test_promote_blocked_on_empty_sources(self):
        """CA-01.3: sources: [] vacío en tipo que requiere (p.ej. US) bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
sources: []
---

## Historia

Contenido.
""")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "sources" in str(exc_info.value).lower()

    def test_promote_blocked_on_draft_source(self):
        """CA-01.3: Referencia a fuente en draft bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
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
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "draft" in str(exc_info.value).lower() or "stable" in str(exc_info.value).lower()

    def test_promote_allowed_on_clean_document(self):
        """CA-01.1 OK: documento limpio se permite"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Crear fuente stable primero
            (tmp_path / "imd_stable.md").write_text("""---
type: IMD
status: stable
---

IMD aquí.
""")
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
            is_promotable, errors = okf_check_promotable(str(tmp_path), str(doc))
            assert is_promotable
            assert len(errors) == 0

    def test_promote_allowed_with_force_flag(self):
        """CA-01.4: force=True permite bypass"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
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

    def test_promote_detects_fixme_marker(self):
        """CA-01.2: Marcador FIXME bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
---

## Requisitos

FIXME: completar esto
""")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "FIXME" in str(exc_info.value) or "marker" in str(exc_info.value).lower()

    def test_promote_detects_por_definir_marker(self):
        """CA-01.2: Marcador 'por definir' bloquea"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
---

## Requisitos

- Requisito 1: por definir
""")
            with pytest.raises(ValueError) as exc_info:
                okf_check_promotable(str(tmp_path), str(doc))
            assert "marker" in str(exc_info.value).lower() or "por definir" in str(exc_info.value).lower()


class TestOkfDrift:
    """Test okf_drift() para detectar cambios en archivos stable"""

    def test_drift_detected_on_modified_file(self):
        """Detecta cuando un archivo stable fue modificado"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "stable_doc.md"
            original_content = """---
type: US
status: stable
---

## Historia

Original.
"""
            doc.write_text(original_content)

            # Simular registro de aprobación
            from iap_kbm_core.okf_promote import okf_sha, _okf_rel
            original_sha = okf_sha(doc)
            recs = [{'path': _okf_rel(str(tmp_path), doc), 'sha256': original_sha}]

            # Verificar que sin cambios, no hay drift
            drift = okf_drift(str(tmp_path), recs)
            assert len(drift) == 0

            # Modificar archivo
            doc.write_text("""---
type: US
status: stable
---

## Historia

Modificado.
""")
            # Ahora debe detectar drift
            drift = okf_drift(str(tmp_path), recs)
            assert len(drift) > 0
            assert str(recs[0]['path']) in drift[0] or 'stable_doc.md' in drift[0]

    def test_drift_detected_on_deleted_file(self):
        """Detecta cuando un archivo stable fue eliminado"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "stable_doc.md"
            doc.write_text("---\ntype: US\nstatus: stable\n---\n\nContent")

            from iap_kbm_core.okf_promote import okf_sha, _okf_rel
            sha = okf_sha(doc)
            recs = [{'path': _okf_rel(str(tmp_path), doc), 'sha256': sha}]

            # Eliminar archivo
            doc.unlink()

            # Debe detectar drift
            drift = okf_drift(str(tmp_path), recs)
            assert len(drift) > 0


class TestOkfPromoteIntegration:
    """Integración: okf_promote() ahora usa okf_check_promotable()"""

    def test_promote_respects_blocking_conditions(self):
        """okf_promote() respeta bloqueos de okf_check_promotable()"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
x-condition: has-assumptions
---

## Historia

Contenido.
""")
            # Intentar promover sin force debe fallar
            with pytest.raises(ValueError):
                okf_promote(str(tmp_path), [doc], force=False)

            # Archivo debe seguir en draft
            assert okf_meta(doc)[1] == "draft"

    def test_promote_succeeds_with_valid_document(self):
        """okf_promote() promociona documento válido"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            # Crear fuente stable
            (tmp_path / "imd.md").write_text("""---
type: IMD
status: stable
---

IMD estable.
""")
            doc = tmp_path / "us.md"
            doc.write_text("""---
type: US
status: draft
sources:
  - id: imd-ref
    resource: imd.md
---

## Historia

Válida.

[^imd-ref]
""")
            # Promover debe funcionar
            recs = okf_promote(str(tmp_path), [doc])
            assert len(recs) == 1
            assert recs[0]['path'] == 'us.md'
            assert len(recs[0]['sha256']) == 64  # SHA256 hex es 64 caracteres
            # Archivo debe estar en stable
            assert okf_meta(doc)[1] == "stable"


class TestValidateOkf:
    """RF-02 Validación Estricta"""

    def test_validate_x_condition_draft_clean(self):
        from iap_kbm_core.validate_okf import validate_okf_x_condition
        errors = validate_okf_x_condition("x-condition: clean", "draft")
        assert len(errors) == 0

    def test_validate_stable_null_required(self):
        from iap_kbm_core.validate_okf import validate_okf_x_condition
        errors = validate_okf_x_condition("x-condition: has-assumptions", "stable")
        assert len(errors) > 0

    def test_validate_citations_declared_not_cited(self):
        from iap_kbm_core.validate_okf import validate_okf_citations
        fm = "sources:\n  - id: ref1\n    resource: doc.md"
        body = "No cita aquí"
        errors = validate_okf_citations(fm, body, strict=True)
        assert len(errors) > 0 and "ref1" in errors[0]

    def test_validate_contract_requires_bounded_context(self):
        from iap_kbm_core.validate_okf import validate_okf_contracts
        errors = validate_okf_contracts("type: AGG", "AGG", strict=True)
        assert len(errors) > 0 and "bounded_context_id" in errors[0]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
