#!/usr/bin/env python3
"""Control local del run de data-modeling-database-design (G0-G6) con el núcleo común STD-RUN-001 (run_core.py). Requiere PyYAML."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # funciona también con python -I
# Núcleo común STD-RUN-001 (paquete iap-kbm-core, plugins/scripts/iap_kbm_core del repositorio). Si falta, se instala una
# vez en ~/.iap_kbm/core-<versión> y luego se importa. Ver plugins/DISENO-estandar-orquestadores.md §3.
import os as _boot_os, shutil as _boot_sh, subprocess as _boot_sp, sys as _boot_sys
_CORE_VERSION = '0.2.0'
_CORE_DIR = _boot_os.path.join(_boot_os.path.expanduser('~'), '.iap_kbm', 'core-' + _CORE_VERSION)
_CORE_SPEC = ('iap-kbm-core @ git+https://github.com/ianache/ia-plugins-marketplace.git@core-v' + _CORE_VERSION
              + '#subdirectory=plugins/scripts/iap_kbm_core')
def _load_core():
    try:
        from iap_kbm_core import run_core
        return run_core
    except ImportError:
        pass
    _boot_sys.path.insert(0, _CORE_DIR)
    try:
        from iap_kbm_core import run_core
        return run_core
    except ImportError:
        pass
    _boot_sh.rmtree(_CORE_DIR, ignore_errors=True)
    r = _boot_sp.run([_boot_sys.executable, '-m', 'pip', 'install', '--quiet', '--target', _CORE_DIR, _CORE_SPEC],
                     capture_output=True, text=True)
    if r.returncode != 0:
        _boot_sys.exit('No se pudo instalar iap-kbm-core ' + _CORE_VERSION + ' (requiere Python con pip y acceso a GitHub).\n'
                       'Instale manualmente:\n  ' + _boot_sys.executable + ' -m pip install "' + _CORE_SPEC + '"\n' + r.stderr[-800:])
    from iap_kbm_core import run_core
    return run_core
run_core = _load_core()

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
PM = json.loads((PLUGIN / 'assets' / 'pathmap.json').read_text(encoding='utf-8-sig'))
PLUGIN_VERSION = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
SKILLS = ['dm-schema-reconstruction-analyzer', 'dm-data-boundary-designer', 'dm-logical-model-designer', 'dm-physical-model-designer', 'dm-database-migration-designer', 'dm-data-design-validator']
# (índice de skill, gate de cierre). El número de gate es fijo por skill: G1 As-Is, G2 ownership, G3 lógico, G4 físico, G5 migración, G6 validación.
# Una tarea entra por el gate de cierre de la anterior (G0 la primera), nunca por su propio gate.
STEPS = {'greenfield': [(2, 2), (3, 3), (4, 4), (5, 5), (6, 6)], 'brownfield': [(1, 1), (2, 2), (6, 6)], 'evolution': [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6)]}


def _skills_of(v): return [v] if isinstance(v, str) else list(v)


def init_args(p):
    p.add_argument('--scenario', required=True, choices=list(STEPS))


def _outputs(run_id, skill):
    root = PM['deliverable_root'].format(run_id=run_id).strip('/')
    return [{'type': PM['output_types'][rel], 'path': root + '/' + rel} for rel, s in PM['output_files'].items() if skill in _skills_of(s)]


def build_plan(a):
    steps = STEPS[a.scenario]; tasks = []
    for i, (si, g) in enumerate(steps, 1):
        tasks.append({'id': 'T%02d' % i, 'skill': SKILLS[si - 1], 'depends_on': ['T%02d' % (i - 1)] if i > 1 else [], 'requires_gates': ['G0' if i == 1 else 'G%d' % steps[i - 2][1]],
                      'gate': 'G%d' % g, 'outputs': _outputs(a.run_id, SKILLS[si - 1])})
    gates = ['G0'] + [t['gate'] for t in tasks]
    pg = [{'id': g, 'title': g, 'after': [t['id'] for t in tasks if t['gate'] == g], 'requires': [gates[i - 1]] if i else [], 'proposal': 'optional'} for i, g in enumerate(gates)]
    return {'scenario': a.scenario, 'tasks': tasks, 'gates': pg}


def init_meta(a):
    d = PM['deliverable_root'].format(run_id=a.run_id).strip('/'); (pathlib.Path(a.workspace).resolve() / d).mkdir(parents=True, exist_ok=True)
    return {'scenario': a.scenario, 'design_root': d}


def build_scope(a):
    return {'schema_version': '2.0', 'scenario': a.scenario, 'sources': [], 'adr_refs': [], 'service_ids': [], 'bounded_context_ids': [], 'schema_ids': []}


def approve_checks(r, gate):
    if gate == 'G0':
        s = run_core._load(r.f('scope.yaml'))
        if not s.get('sources') or not s.get('adr_refs'): run_core.fail('G0 requiere fuentes y ADR')


def task_checks(r, t, to):
    errs = []
    for o in t['outputs']:
        p = r.ws / o['path']
        if not p.is_file() or not p.read_text(encoding='utf-8', errors='replace').strip(): errs.append('entregable ausente o vacío: ' + o['path'])
    return errs


def check_extra(r):
    out = [] if r.run.get('pathmap_version') == PM['pathmap_version'] else ['versión de pathmap distinta de ' + PM['pathmap_version']]
    if any(t['skill'] not in SKILLS for t in r.plan['tasks']): out.append('skill desconocida')
    return out


# ---- migración de runs anteriores (execution-plan.json + gate-register.json con `approved`) ----
_FILES = ('execution-plan.json', 'gate-register.json', 'scope-manifest.json')
_TMAP = {'NEEDS_REVIEW': 'IN_REVIEW'}


def _legacy_reader(d, ws, spec=None):
    p = json.loads((d / _FILES[0]).read_text(encoding='utf-8-sig')); g = json.loads((d / _FILES[1]).read_text(encoding='utf-8-sig')); sc = json.loads((d / _FILES[2]).read_text(encoding='utf-8-sig'))
    rid = d.name; tasks = [{'id': t['id'], 'skill': t['skill'], 'depends_on': t['depends_on'], 'requires_gates': [t['entry_gate']], 'gate': t['completion_gate'], 'outputs': _outputs(rid, t['skill'])} for t in p['tasks']]
    gl = list(g); pg = [{'id': k, 'title': k, 'after': [t['id'] for t in tasks if t['gate'] == k], 'requires': [gl[i - 1]] if i else [], 'proposal': 'optional'} for i, k in enumerate(gl)]
    led = {'schema_version': run_core.SCHEMA, 'tasks': {}, 'history': []}
    for t in p['tasks']:
        led['tasks'][t['id']] = {'status': _TMAP.get(t['state'], t['state']), 'execution_id': None, 'evidence': [{'source': e} for e in t.get('evidence', [])], 'at_risk': t.get('at_risk'), 'updated_at': run_core.now()}
    for h in p.get('history', []): led['history'].append({'task': h['task'], 'from': _TMAP.get(h['from'], h['from']), 'to': _TMAP.get(h['to'], h['to']), 'at': h['at'], 'actor': h.get('actor'), 'reason': h.get('reason')})
    gs = {}
    for k, x in g.items():
        if x.get('approved'): gs[k] = {'status': 'APPROVED', 'proposal': None, 'decision': {'actor': x['actor'], 'evidence': x['evidence'], 'at': x.get('at'), 'actor_authenticated_by_script': False}, 'artifacts': x.get('artifacts') or [], 'at_risk': x.get('at_risk')}
        else: gs[k] = {'status': 'REOPENED' if x.get('reopened') else 'PENDING', 'proposal': None, 'decision': None, 'artifacts': [], 'at_risk': None}
        for k2 in ('reopened', 'risk_accepted'):
            if x.get(k2): gs[k][k2] = x[k2]
    meta = {'scenario': p['scenario'], 'design_root': PM['deliverable_root'].format(run_id=rid).strip('/')}
    return ({'schema_version': run_core.SCHEMA, 'run_id': rid, 'revision': 0, 'scenario': p['scenario'], 'tasks': tasks, 'gates': pg}, led, gs, meta, PM['pathmap_version'], None, dict(sc, schema_version='2.0'))


SPEC = {'plugin': 'data-modeling-database-design', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': PM['pathmap_version'], 'orchestrator_root': PM['orchestrator_root'],
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'build_scope': build_scope, 'approve_checks': approve_checks, 'task_checks': task_checks,
        'check_extra': check_extra, 'require_review': True, 'legacy': 'dm-execution-plan-json', 'legacy_formats': {'dm-execution-plan-json': (_legacy_reader, _FILES)}}

if __name__ == '__main__':
    run_core.main(SPEC)
