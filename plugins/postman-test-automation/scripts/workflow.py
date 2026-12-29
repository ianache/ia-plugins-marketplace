#!/usr/bin/env python3
"""Orquestador de Postman Test Automation (T01-T06) con STD-RUN-001."""
import json, pathlib, sys

import sys
_CORE_VERSION = '0.5.0'
_LOCAL_CORE = next((d / 'scripts' / 'iap_kbm_core' for d in pathlib.Path(__file__).resolve().parents
                    if (d / 'scripts' / 'iap_kbm_core' / 'iap_kbm_core' / 'run_core.py').is_file()), None)
if _LOCAL_CORE is not None:
    sys.path.insert(0, str(_LOCAL_CORE))
from iap_kbm_core import run_core, __version__
if __version__ != _CORE_VERSION:
    raise RuntimeError('Core version mismatch: ' + __version__)

PATHMAP_VERSION = '1.0.0'
GATES = ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']
TASKS = [
    ('T01', 'postman-context-impact-analyzer', 'G1', ['TC-ANALYSIS']),
    ('T02', 'postman-collection-designer', 'G2', ['COLLECTION-DESIGN']),
    ('T03', 'postman-test-data-manager', 'G3', ['PTA']),
    ('T04', 'postman-test-case-automator', 'G4', ['TC-MAPPING']),
    ('T05', 'postman-automation-reviewer', 'G5', ['AUTOMATION-REVIEW']),
    ('T06', 'postman-newman-executor', 'G6', ['NEWMAN-RESULTS']),
]


def _find(rel):
    for d in pathlib.Path(__file__).resolve().parents:
        f = d / rel
        if f.is_file(): return json.loads(f.read_text(encoding='utf-8'))
    raise SystemExit(rel + ' no encontrado')


_PM = _find('assets/pathmap.json')
# Map output types to their task directories
OUT_DIR = {
    'TC-ANALYSIS': 'tasks/T01',
    'COLLECTION-DESIGN': 'tasks/T02',
    'TEST-DATA-PLAN': 'tasks/T03',
    'PTA': 'tasks/T03',
    'TC-MAPPING': 'tasks/T04',
    'AUTOMATION-REVIEW': 'tasks/T05',
    'NEWMAN-RESULTS': 'tasks/T06'
}
ORCH_ROOT = _PM['artifact_routing']['run_control'].rstrip('/').replace('<run-id>', '')
PLUGIN_VERSION = _find('.claude-plugin/plugin.json')['version']
SCENARIOS = {'greenfield': [], 'brownfield': [], 'evolution': [], 'regression': []}


def _omitted(a):
    return list(SCENARIOS.get(a.scenario, []))


def init_args(p):
    p.add_argument('--scenario', required=True, choices=sorted(SCENARIOS))
    p.add_argument('--microservice', required=False, default='default-service', help='Microservice name for document routing')


def build_plan(a):
    omitted = _omitted(a)
    chosen = [t for t in TASKS if t[2] not in omitted]
    inc = [g for g in GATES if g not in omitted]
    microservice = getattr(a, 'microservice', 'default-service')
    tasks = []
    prev = None
    for tid, skill, gate, outs in chosen:
        deps = [prev] if prev else []
        outputs = []
        for o in outs:
            path_template = OUT_DIR.get(o, f'testing/{o}/')
            path = path_template.replace('<microservice>', microservice)
            outputs.append({'type': o, 'path': path})
        tasks.append({
            'id': tid, 'skill': skill, 'gate': gate, 'depends_on': deps,
            'requires_gates': [inc[inc.index(gate) - 1]] if inc.index(gate) > 0 else [],
            'outputs': outputs
        })
        prev = tid
    gates = []
    for g in GATES:
        e = {
            'id': g, 'title': g,
            'after': [t['id'] for t in tasks if t['gate'] == g],
            'proposal': 'optional',
            'requires': [inc[inc.index(g) - 1]] if g in inc and inc.index(g) > 0 else []
        }
        if g in omitted:
            e['omitted'] = {}
        gates.append(e)
    return {'tasks': tasks, 'gates': gates}


def init_meta(a):
    return {'scenario': a.scenario, 'omitted_gates': _omitted(a)}


def check_extra(r):
    return [] if r.run.get('pathmap_version') == PATHMAP_VERSION else ['pathmap version distinta de ' + PATHMAP_VERSION]


SPEC = {
    'plugin': 'postman-test-automation',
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
