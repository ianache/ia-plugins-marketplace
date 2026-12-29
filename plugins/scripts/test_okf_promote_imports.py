"""Test that okf_promote exports are properly accessible."""


def test_okf_promote_import():
    from iap_kbm_core.okf_promote import okf_promote
    assert callable(okf_promote)


def test_okf_drift_import():
    from iap_kbm_core.okf_promote import okf_drift
    assert callable(okf_drift)


def test_all_governance_functions():
    from iap_kbm_core.okf_promote import (
        okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift
    )
    assert all(callable(f) for f in [
        okf_check_promotable, okf_set_status, okf_meta, okf_promote, okf_drift
    ])
