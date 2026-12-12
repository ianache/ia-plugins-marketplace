#!/usr/bin/env python3
"""Control local del run de ux-design con el núcleo común STD-RUN-001 (run_core.py). No publica ni autentica aprobaciones. Requiere PyYAML."""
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

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
PATHMAP = json.loads((PLUGIN / 'assets' / 'pathmap.json').read_text(encoding='utf-8-sig'))
PLUGIN_VERSION = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
SKILLS = ['ux-ui-orchestrator', 'ux-requirements-analyzer', 'user-flow-designer', 'ui-spec-writer', 'stitch-ui-generator|claude-design-orchestrator',
          'accessibility-reviewer', 'figma-design-validator', 'ux-development-handoff']
GATES = ['G%d' % i for i in range(8)]
# Tipos OKF que produce la skill que cierra cada gate. G4 (generación en Stitch/Claude Design) no produce documentos OKF.
GATE_TYPES = {'G1': ['UXR'], 'G2': ['FLW'], 'G3': ['SCR', 'CMP', 'TKN'], 'G5': ['CFR'], 'G6': ['CFR'], 'G7': ['HOF', 'CTLG', 'CFR']}


def _dirs(t):
    d = PATHMAP['document_types'].get(t)
    if d: return [d]
    return [v['path'] for v in PATHMAP['catalog_role_routes'].values() if v.get('type') == t]


def _outputs(gate): return [{'type': t, 'path': d.rstrip('/')} for t in GATE_TYPES.get(gate, []) for d in _dirs(t)]


def init_args(p):
    p.add_argument('--initiative', required=True); p.add_argument('--mode', required=True, choices=['greenfield', 'brownfield', 'evolution'])
    p.add_argument('--scenario', required=True, choices=list('ABCDEFG')); p.add_argument('--baseline')


def build_plan(a):
    if a.mode in ('brownfield', 'evolution') and not (a.baseline and a.baseline.strip()): run_core.fail('brownfield y evolution requieren --baseline verificable')
    if a.mode == 'greenfield' and a.baseline: run_core.fail('greenfield no acepta baseline como línea base existente')
    tasks = [{'id': 'T-%02d' % i, 'skill': s, 'gate': 'G%d' % i, 'depends_on': [], 'requires_gates': ['G%d' % (i - 1)] if i else [], 'outputs': _outputs('G%d' % i)} for i, s in enumerate(SKILLS)]
    gates = [{'id': 'G%d' % i, 'title': 'G%d' % i, 'after': ['T-%02d' % i], 'requires': ['G%d' % (i - 1)] if i else [], 'proposal': 'required'} for i in range(8)]
    return {'tasks': tasks, 'gates': gates}


def init_meta(a): return {'initiative': a.initiative, 'lifecycle_mode': a.mode, 'ux_scenario': a.scenario, 'baseline_ref': a.baseline}


def _legacy_adapt(plan, g):
    for t in plan['tasks']: t['outputs'] = _outputs(t['gate'])


def check_extra(r):
    return [] if r.run.get('pathmap_version') == PATHMAP['pathmap_version'] else ['versión de pathmap distinta de ' + PATHMAP['pathmap_version']]


SPEC = {'plugin': 'ux-design', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': PATHMAP['pathmap_version'], 'orchestrator_root': PATHMAP['operational_artifacts']['orchestrator_root'],
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'check_extra': check_extra, 'require_review': True, 'legacy': 'family-d', 'legacy_adapt': _legacy_adapt}

if __name__ == '__main__':
    run_core.main(SPEC)
