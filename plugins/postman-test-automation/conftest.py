"""Pytest configuration - add iap_kbm_core to sys.path."""
import sys
from pathlib import Path

# Add iap_kbm_core directory to Python path
iap_kbm_core_path = Path(__file__).parent.parent.parent / 'scripts' / 'iap_kbm_core'
if str(iap_kbm_core_path) not in sys.path:
    sys.path.insert(0, str(iap_kbm_core_path))
