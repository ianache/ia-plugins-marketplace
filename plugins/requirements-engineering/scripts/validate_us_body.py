#!/usr/bin/env python3
"""Verifica el cuerpo y las dependencias de las User Stories (alias de scripts/us_body.py).

    python scripts/validate_us_body.py --workspace <raíz>

Existe en la raíz del plugin para que el comando documentado en los skills funcione desde ahí.
La copia del skill af-user-story-designer delega en este mismo código.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from us_body import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
