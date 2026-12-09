#!/usr/bin/env python3
"""Verificación del cuerpo y dependencias de User Stories (delegada en scripts/us_body.py de la raíz del plugin).

    python scripts/validate_us_body.py --workspace <raíz>
"""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from us_body import main
if __name__ == '__main__':
    sys.exit(main())
