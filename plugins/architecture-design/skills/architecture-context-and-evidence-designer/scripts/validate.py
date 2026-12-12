#!/usr/bin/env python3
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
from iap_kbm_core.validators import main
if __name__=='__main__': raise SystemExit(main(sys.argv[1:]))
