#!/usr/bin/env python3
"""Orquestador de Playwright Test Automation (T01-T06) sobre iap_kbm_core (STD-RUN-001).

Las automatizaciones viven en el componente web, siempre bajo `codebase/<AUT>/`.
AUT (application under test) lo define el usuario o se infiere de los TC/ATC del SSP-xxx del sprint.
El core escribe y controla el run; este fichero solo declara el SPEC del plugin.
"""
import json, pathlib, re, sys

_HERE = pathlib.Path(__file__).resolve()


def _core():
    """Localiza el núcleo común `iap_kbm_core` en el repositorio (plugins/scripts/iap_kbm_core)."""
    for d in _HERE.parents:
        c = d / 'scripts' / 'iap_kbm_core'
        if (c / 'iap_kbm_core').is_dir():
            sys.path.insert(0, str(c))
            from iap_kbm_core import run_core
            return run_core
    raise SystemExit('iap_kbm_core no encontrado: se esperaba plugins/scripts/iap_kbm_core')


run_core = _core()

PATHMAP_VERSION = '1.0.0'
AUT_RE = re.compile(r'^[a-z][a-z0-9-]{1,62}$')
COMPONENTS = ['shell', 'micro-ui', 'web-app']
# (tarea, skill, gate de salida, tipos OKF producidos)
TASKS = [
    ('T01', 'playwright-context-impact-analyzer', 'G1', ['QFA']),
    ('T02', 'playwright-automation-designer', 'G2', ['QTE']),
    ('T03', 'playwright-test-data-manager', 'G3', ['TDR', 'TDA']),
    ('T04', 'playwright-test-case-automator', 'G4', ['AT']),
    ('T05', 'playwright-automation-reviewer', 'G5', ['QER']),
    ('T06', 'playwright-test-executor', 'G6', ['EXEC', 'EVD']),
]
GATES = ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']
SCENARIOS = ['greenfield', 'brownfield', 'evolution', 'regression']


def _find(rel):
    for d in _HERE.parents:
        f = d / rel
        if f.is_file():
            return json.loads(f.read_text(encoding='utf-8'))
    raise SystemExit(rel + ' no encontrado')


_PM = _find('assets/pathmap.json')
PLUGIN_VERSION = _find('.claude-plugin/plugin.json')['version']
ORCH_ROOT = _PM['artifact_routing']['run_control'].rstrip('/').replace('<run-id>', '')


def _aut(value):
    if not AUT_RE.match(value or ''):
        raise SystemExit('AUT inválido %r: minúsculas, dígitos y guiones (p. ej. shop-web)' % value)
    return value


def _outputs(aut, types):
    """Rutas de salida de una tarea: solo bajo codebase/<AUT>/ (pathmap.document_types)."""
    out = []
    for t in types:
        rel = _PM['document_types'][t].replace('<aut>', aut)
        out.append({'type': t, 'path': rel})
    return out


def _code_outputs(aut, task):
    """Código Playwright de la tarea bajo codebase/<AUT>/e2e (no es documento OKF)."""
    base = _PM['artifact_routing']['e2e_root'].replace('<aut>', aut)
    if task == 'T04':
        return [{'type': 'PLAYWRIGHT-CODE', 'path': base + 'tests/'},
                {'type': 'PLAYWRIGHT-CODE', 'path': base + 'pages/'},
                {'type': 'PLAYWRIGHT-CODE', 'path': base + 'playwright.config.ts'}]
    if task == 'T03':
        return [{'type': 'PLAYWRIGHT-CODE', 'path': base + 'fixtures/'}]
    return []


def init_args(p):
    p.add_argument('--aut', required=True, help='Application under test: nombre del componente bajo codebase/<AUT>/')
    p.add_argument('--component', default='web-app', choices=COMPONENTS, help='Tipo de componente web del AUT')
    p.add_argument('--sprint-ssp', default=None, help='Referencia SSP-xxx del alcance del sprint (origen de TC/ATC)')
    p.add_argument('--scenario', required=True, choices=SCENARIOS)


def build_plan(a):
    aut = _aut(a.aut)
    tasks, prev = [], None
    for tid, skill, gate, types in TASKS:
        outputs = _outputs(aut, types) + _code_outputs(aut, tid)
        requires = ['G0'] if tid == 'T01' else [GATES[GATES.index(gate) - 1]]
        tasks.append({'id': tid, 'skill': skill, 'gate': gate,
                      'depends_on': [prev] if prev else [],
                      'requires_gates': requires, 'outputs': outputs})
        prev = tid
    gates = []
    for i, g in enumerate(GATES):
        gates.append({'id': g, 'title': g,
                      'after': [t['id'] for t in tasks if t['gate'] == g],
                      'requires': [GATES[i - 1]] if i else [],
                      'proposal': 'optional'})
    return {'tasks': tasks, 'gates': gates}


def init_meta(a):
    return {'aut': _aut(a.aut), 'component': a.component, 'sprint_ssp': a.sprint_ssp,
            'scenario': a.scenario, 'codebase_root': 'codebase/' + a.aut + '/'}


def check_extra(r):
    """Invariante de ubicación: toda salida del plan cuelga de codebase/<AUT>/ y no escapa del workspace."""
    aut = ((r.run or {}).get('meta') or {}).get('aut')
    if not aut:
        return ['run sin AUT registrado en run.yaml']
    prefix = 'codebase/%s/' % aut
    errors = []
    for t in r.plan['tasks']:
        for o in t.get('outputs', []):
            p = o['path']
            if not p.startswith(prefix) or '..' in pathlib.PurePosixPath(p).parts:
                errors.append('%s: salida fuera de %s: %s' % (t['id'], prefix, p))
    if r.run.get('pathmap_version') != PATHMAP_VERSION:
        errors.append('pathmap version distinta de ' + PATHMAP_VERSION)
    # STD-OKF-001: los documentos .md que existan deben validar (tipo registrado, frontmatter, campos obligatorios)
    from iap_kbm_core.validators import validate_okf_file
    for t in r.plan['tasks']:
        for o in t.get('outputs', []):
            f = pathlib.Path(r.ws) / o['path']
            if f.is_file() and f.suffix == '.md':
                errors += ['%s %s: %s' % (t['id'], o['path'], e) for e in validate_okf_file(str(f), strict_kb=True)]
    return errors


SPEC = {
    'plugin': 'playwright-test-automation',
    'plugin_version': PLUGIN_VERSION,
    'pathmap_version': PATHMAP_VERSION,
    'orchestrator_root': ORCH_ROOT,
    'build_plan': build_plan,
    'init_args': init_args,
    'init_meta': init_meta,
    'check_extra': check_extra,
    'require_review': True,
    'gate_evidence': 'file',
}

if __name__ == '__main__':
    run_core.main(SPEC)
