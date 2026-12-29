"""Test that iap_kbm_core exports are properly accessible."""


def test_import_validate_okf_file():
    """Verify validate_okf_file is accessible from iap_kbm_core.validators"""
    from iap_kbm_core.validators import validate_okf_file
    assert callable(validate_okf_file)


def test_import_okf_promote_functions():
    """Verify okf_promote functions are accessible"""
    from iap_kbm_core.okf_promote import (
        okf_promote, okf_drift, okf_meta, okf_set_status,
        okf_check_promotable, okf_sha, _okf_rel
    )
    assert all(callable(f) for f in [
        okf_promote, okf_drift, okf_meta, okf_set_status,
        okf_check_promotable, okf_sha, _okf_rel
    ])


def test_iap_kbm_core_package_structure():
    """Verify iap_kbm_core is importable"""
    import iap_kbm_core
    assert hasattr(iap_kbm_core, 'validators')
    assert hasattr(iap_kbm_core, 'okf_promote')
