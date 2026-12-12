#!/usr/bin/env python3
"""Informa los tipos documentales que producen las skills de un plugin y no tienen ubicación en su pathmap (STD-RUN-001 §6).

Heurística: tipos = `type:` del frontmatter de las plantillas (`**/templates/*.md`). Ubicación = clave en `document_types`,
`artifacts`, `okf_types`, `files[*].type`, `catalog_role_routes[*].type`, o el plugin declara `output_files` (archivos exactos).
Uso: check_pathmap.py [--json]
"""
import json, pathlib, re, sys

PLUGINS = pathlib.Path(__file__).resolve().parent.parent


def produced(plugin):
    out = set()
    for f in plugin.rglob('templates/*.md'):
        m = re.search(r'^type:\s*["\']?([A-Za-z0-9_-]+)', f.read_text(encoding='utf-8-sig'), re.M)
        if m: out.add(m.group(1).upper())
    return out


def mapped(pm):
    keys = set()
    for k in ('document_types', 'artifacts'):
        if isinstance(pm.get(k), dict): keys |= {x.upper() for x in pm[k]}
    # okf_types asigna a cada slug su código OKF (p. ej. topology -> ITP): el tipo que cuenta como mapeado es el código
    if isinstance(pm.get('okf_types'), dict): keys |= {str(x).upper() for x in pm['okf_types'].values()}
    for v in (pm.get('files') or {}).values(): keys.add(str(v.get('type', '')).upper())
    for v in (pm.get('catalog_role_routes') or {}).values(): keys.add(str(v.get('type', '')).upper())
    return keys


def gaps():
    res = {}
    for plugin in sorted(p for p in PLUGINS.iterdir() if (p / 'skills').is_dir()):
        pf = plugin / 'assets' / 'pathmap.json'
        if not pf.is_file(): res[plugin.name] = ['SIN_PATHMAP']; continue
        pm = json.loads(pf.read_text(encoding='utf-8-sig'))
        if pm.get('output_files'): continue
        miss = sorted(produced(plugin) - mapped(pm))
        if miss: res[plugin.name] = miss
    return res


if __name__ == '__main__':
    g = gaps(); print(json.dumps(g, indent=2, ensure_ascii=False) if '--json' in sys.argv else '\n'.join('%s: %s' % (k, ', '.join(v)) for k, v in g.items()) or 'sin brechas')
