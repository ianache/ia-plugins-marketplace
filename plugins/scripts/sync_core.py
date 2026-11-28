#!/usr/bin/env python3
"""Mantiene idénticas las copias de run_core.py en los plugins (STD-RUN-001).

Fuente: plugins/scripts/run_core.py. Destinos: carpetas listadas en plugins/scripts/run_core.targets (una por línea,
relativa a plugins/, sin comentarios en la línea). Uso: sync_core.py --check | --apply
"""
import argparse, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
PLUGINS = HERE.parent
SRC = HERE / 'run_core.py'
TARGETS = HERE / 'run_core.targets'


def destinations():
    if not TARGETS.is_file(): return []
    return [PLUGINS / l.strip() for l in TARGETS.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]


def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true'); g.add_argument('--apply', action='store_true')
    a = ap.parse_args(); src = SRC.read_bytes(); bad = 0; dests = destinations()
    for d in dests:
        f = d / 'run_core.py'
        if not f.is_file() or f.read_bytes() != src:
            bad += 1; print(('actualizado: ' if a.apply else 'desincronizado: ') + str(f.relative_to(PLUGINS)))
            if a.apply: d.mkdir(parents=True, exist_ok=True); f.write_bytes(src)
    print('run_core: %d destino(s), %d discrepancia(s)' % (len(dests), 0 if a.apply else bad))
    sys.exit(1 if bad and a.check else 0)


if __name__ == '__main__':
    main()
