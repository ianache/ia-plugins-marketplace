"""Pytest configuration - añade iap_kbm_core (plugins/scripts/iap_kbm_core) al sys.path."""
import sys
from pathlib import Path

iap_kbm_core_path = Path(__file__).resolve().parent.parent / 'scripts' / 'iap_kbm_core'
if str(iap_kbm_core_path) not in sys.path:
    sys.path.insert(0, str(iap_kbm_core_path))
