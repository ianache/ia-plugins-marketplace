#!/usr/bin/env python3
"""Mantiene idéntico el bloque `okf-promote` en todos los scripts que lo incluyen.

Fuente: plugins/scripts/okf_promote_block.py. Uso: sync_promote.py --check | --apply
Un script participa si contiene los marcadores `# BEGIN okf-promote` / `# END okf-promote`.
"""
import argparse, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
PLUGINS = HERE.parent
SRC = (HERE / 'okf_promote_block.py').read_text(encoding='utf-8').rstrip('\n')
BLOCK = re.compile(r'^# BEGIN okf-promote\n.*?^# END okf-promote$', re.S | re.M)


def targets():
    for f in sorted(PLUGINS.rglob('*.py')):
        if f == HERE / 'okf_promote_block.py' or 'node_modules' in f.parts: continue
        try: t = f.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError): continue
        if '# BEGIN okf-promote' in t: yield f, t


def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true'); g.add_argument('--apply', action='store_true')
    a = ap.parse_args(); bad = n = 0
    for f, t in targets():
        n += 1
        new = BLOCK.sub(lambda m: SRC, t, count=1)
        if new != t:
            bad += 1
            if a.apply: f.write_text(new, encoding='utf-8')
            print(('actualizado: ' if a.apply else 'desincronizado: ') + str(f.relative_to(PLUGINS)))
    print('okf-promote: %d script(s), %d discrepancia(s)' % (n, 0 if a.apply else bad))
    sys.exit(1 if bad and a.check else 0)


if __name__ == '__main__':
    main()
