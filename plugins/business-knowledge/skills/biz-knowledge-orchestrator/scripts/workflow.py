#!/usr/bin/env python3
"""Control local y auditable del run de Business Knowledge (G0-G6) con el núcleo común STD-RUN-001 (run_core.py). Requiere PyYAML."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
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

PATHMAP_VERSION = '2.0.0'
GATES = ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']
# (id, skill, gate de cierre, entregables). El gate de entrada es siempre el gate incluido previo.
TASKS = [
    ('T01', 'biz-context-objectives-analyst', 'G1', ['BCP', 'BO']),
    ('T02', 'biz-stakeholder-capability-mapper', 'G2', ['STK', 'BCAP']),
    ('T03', 'biz-glossary-curator', 'G3', ['TRM']),
    ('T04', 'biz-rules-modeler', 'G4', ['BR']),
    ('T05', 'biz-information-model-designer', 'G5', ['IMD']),
    ('T07', 'biz-scenario-modeler', 'G5', ['BSN']),
    ('T06', 'biz-pack-validator-publisher', 'G6', ['BCP']),
]
# Dependencias explícitas: IMD y BSN dependen de las reglas (T04); G6 valida ambos. Sin entrada = encadenamiento lineal.
DEPS = {'T05': ['T04'], 'T07': ['T04'], 'T06': ['T05', 'T07']}


def _find(rel):
    for d in pathlib.Path(__file__).resolve().parents:
        f = d / rel
        if f.is_file(): return json.loads(f.read_text(encoding='utf-8'))
    raise SystemExit(rel + ' no encontrado')


_PM = _find('assets/pathmap.json')
OUT_DIR = {k: v.rstrip('/') for k, v in _PM['document_types'].items()}  # fuente única: assets/pathmap.json
ORCH_ROOT = _PM['orchestrator_root'].strip('/')
PLUGIN_VERSION = _find('.claude-plugin/plugin.json')['version']
# 'incremental' actualiza una línea base existente: omite el contexto y el mapa de actores/capacidades (G1, G2).
OMITTABLE = ['G5']  # D-24: un cambio que no toca el modelo de información puede omitir T05/G5 con justificación
SCENARIOS = {'greenfield': [], 'brownfield': [], 'evolution': [], 'incremental': ['G1', 'G2']}


def _omitted(a):
    return list(SCENARIOS[a.scenario]) + [g for g in (getattr(a, 'omit', None) or []) if g not in SCENARIOS[a.scenario]]


def init_args(p):
    p.add_argument('--scenario', required=True, choices=sorted(SCENARIOS)); p.add_argument('--justification')
    p.add_argument('--omit', action='append', default=[], choices=OMITTABLE, help='omite el gate G5 y sus tareas T05 (IMD) y T07 (BSN) (requiere --justification)')


def build_plan(a):
    omitted = _omitted(a)
    if omitted and not a.justification: run_core.fail('el escenario ' + a.scenario + ' omite ' + ','.join(omitted) + ': use --justification')
    chosen = [t for t in TASKS if t[2] not in omitted]; chosen_ids = [t[0] for t in chosen]
    inc = [g for g in GATES if g not in omitted]; tasks = []; prev = None
    for tid, skill, gate, outs in chosen:
        if tid in DEPS: deps = [d for d in DEPS[tid] if d in chosen_ids] or ([prev] if prev else [])
        else: deps = [prev] if prev else []
        tasks.append({'id': tid, 'skill': skill, 'gate': gate, 'depends_on': deps, 'requires_gates': [inc[inc.index(gate) - 1]],
                      'outputs': [{'type': o, 'path': OUT_DIR.get(o, ORCH_ROOT + '/' + a.run_id)} for o in outs]})
        prev = tid
    gates = []
    for g in GATES:
        e = {'id': g, 'title': g, 'after': [t['id'] for t in tasks if t['gate'] == g], 'proposal': 'optional',
             'requires': [inc[inc.index(g) - 1]] if g in inc and inc.index(g) > 0 else []}
        if g in omitted: e['omitted'] = {'justification': a.justification}
        gates.append(e)
    return {'tasks': tasks, 'gates': gates}


def init_meta(a):
    return {'scenario': a.scenario, 'omitted_gates': _omitted(a), 'omission_justification': a.justification}


def check_extra(r):
    return [] if r.run.get('pathmap_version') == PATHMAP_VERSION else ['versión de pathmap distinta de ' + PATHMAP_VERSION]


SPEC = {'plugin': 'business-knowledge', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': PATHMAP_VERSION, 'orchestrator_root': ORCH_ROOT,
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'check_extra': check_extra,
        'require_review': True, 'gate_evidence': 'file', 'legacy': 'family-a'}

if __name__ == '__main__':
    run_core.main(SPEC)
