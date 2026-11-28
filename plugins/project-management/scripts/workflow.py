#!/usr/bin/env python3
"""Control local y auditable del run de Project Management (G0-G6) con el núcleo común STD-RUN-001 (run_core.py). Requiere PyYAML."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run_core

PATHMAP_VERSION = '1.0.0'
GATES = ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']
# (id, skill, gate de cierre, entregables). El gate de entrada es siempre el gate incluido previo.
TASKS = [
    ('T01', 'mgt-charter-roadmap-planner', 'G1', ['PCH', 'RMP']),
    ('T02', 'mgt-backlog-iteration-planner', 'G2', ['SSP']),
    ('T03', 'mgt-work-publisher-synchronizer', 'G3', ['gitlab-publication']),
    ('T04', 'mgt-risk-change-controller', 'G4', ['RSK', 'CHG']),
    ('T05', 'mgt-progress-reporting-analyst', 'G5', ['STR']),
    ('T06', 'mgt-release-closure-auditor', 'G6', ['CLS']),
]


def _find(rel):
    for d in pathlib.Path(__file__).resolve().parents:
        f = d / rel
        if f.is_file(): return json.loads(f.read_text(encoding='utf-8'))
    raise SystemExit(rel + ' no encontrado')


_PM = _find('assets/pathmap.json')
OUT_DIR = {k: v.rstrip('/') for k, v in _PM['document_types'].items()}  # fuente única: assets/pathmap.json
ORCH_ROOT = _PM['orchestrator_root'].strip('/')
PLUGIN_VERSION = _find('.claude-plugin/plugin.json')['version']
# 'iteration' parte de un acta y roadmap aprobados (omite G1); 'cadence' es el ciclo periódico de riesgos e informe (solo G4 y G5).
SCENARIOS = {'initiative': [], 'iteration': ['G1'], 'cadence': ['G1', 'G2', 'G3', 'G6']}


def _omitted(a):
    return list(SCENARIOS[a.scenario])


def init_args(p):
    p.add_argument('--scenario', required=True, choices=sorted(SCENARIOS)); p.add_argument('--justification')


def build_plan(a):
    omitted = _omitted(a)
    if omitted and not a.justification: run_core.fail('el escenario ' + a.scenario + ' omite ' + ','.join(omitted) + ': use --justification')
    chosen = [t for t in TASKS if t[2] not in omitted]; chosen_ids = [t[0] for t in chosen]
    inc = [g for g in GATES if g not in omitted]; tasks = []; prev = None
    for tid, skill, gate, outs in chosen:
        deps = [prev] if prev else []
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


SPEC = {'plugin': 'project-management', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': PATHMAP_VERSION, 'orchestrator_root': ORCH_ROOT,
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'check_extra': check_extra,
        'require_review': True, 'gate_evidence': 'file-or-ref', 'legacy': 'family-a'}

if __name__ == '__main__':
    run_core.main(SPEC)
