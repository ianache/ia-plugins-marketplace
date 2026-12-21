#!/usr/bin/env python3
"""Comprueba que el `owner` del frontmatter OKF use un id canónico de plugins/owners-registry.yaml.

Revisa los Markdown con frontmatter `type:` bajo plugins/ (plantillas, ejemplos y estándares). Ignora
los marcadores de plantilla (valores con < >). Un alias registrado se informa como "usar <canónico>";
un valor desconocido, como "no registrado". Termina con 1 si hay hallazgos.
"""
import re
import sys
from pathlib import Path

import yaml

PLUGINS = Path(__file__).resolve().parents[1]
REGISTRY = PLUGINS / 'owners-registry.yaml'
FRONT = re.compile(r'\A---\r?\n(.*?)\r?\n---', re.S)


def load_registry(path=REGISTRY):
    teams = yaml.safe_load(path.read_text(encoding='utf-8'))['teams']
    aliases = {a: tid for tid, t in teams.items() for a in (t.get('aliases') or [])}
    return set(teams), aliases


def owner_of(text):
    m = FRONT.match(text)
    if not m:
        return None
    try:
        fm = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None
    if not isinstance(fm, dict) or 'type' not in fm or 'owner' not in fm:
        return None
    return str(fm['owner']).strip()


def findings(root=PLUGINS, registry=REGISTRY):
    canonical, aliases = load_registry(registry)
    out = []
    for path in sorted(root.rglob('*.md')):
        if '.iap_kbm' in path.parts or path.name == 'CHANGELOG.md':
            continue
        owner = owner_of(path.read_text(encoding='utf-8', errors='replace'))
        if owner is None or owner in canonical or ('<' in owner and '>' in owner):
            continue
        rel = path.relative_to(root).as_posix()
        out.append(f'{rel}: owner {owner!r} es alias, usar {aliases[owner]!r}' if owner in aliases
                   else f'{rel}: owner {owner!r} no registrado en owners-registry.yaml')
    return out


def main():
    problems = findings()
    for p in problems:
        print(p)
    print(f'{len(problems)} owner(s) fuera del registro')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
