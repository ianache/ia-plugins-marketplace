#!/usr/bin/env python3
"""Validador de documentos OKF para postman-automation-orchestrator."""
import subprocess
import sys
from pathlib import Path

# Navigate to repo root: skills/postman-automation-orchestrator/scripts/validate.py
#   parents[0] = scripts/, parents[1] = postman-automation-orchestrator/
#   parents[2] = skills/, parents[3] = postman-test-automation/, parents[4] = plugins/
REPO_ROOT = Path(__file__).resolve().parents[4]  # plugins/
VALIDATE_OKF = REPO_ROOT / 'scripts' / 'iap_kbm_core' / 'iap_kbm_core' / 'validate_okf.py'

if len(sys.argv) < 2:
    print('Uso: python scripts/validate.py documento.md [--publication]')
    sys.exit(2)

if not VALIDATE_OKF.exists():
    print(f'Error: validate_okf.py no encontrado en {VALIDATE_OKF}', file=sys.stderr)
    sys.exit(1)

sys.exit(subprocess.call([sys.executable, str(VALIDATE_OKF), *sys.argv[1:]]))
