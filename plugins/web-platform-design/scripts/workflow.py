#!/usr/bin/env python3
"""Orquestador de Web Platform Design (STD-RUN-001) sobre iap_kbm_core.

G0 de alcance y gates G1..G6 por tarea; el escenario fija qué tareas y gates se usan.
El core escribe y controla el run; este fichero declara el SPEC del plugin.
"""
import json, pathlib, sys

_HERE = pathlib.Path(__file__).resolve()
_CORE_VERSION = '0.5.0'
_LOCAL_CORE = next((d / 'scripts' / 'iap_kbm_core' for d in _HERE.parents
                    if (d / 'scripts' / 'iap_kbm_core' / 'iap_kbm_core' / 'run_core.py').is_file()), None)
if _LOCAL_CORE is not None:
    sys.path.insert(0, str(_LOCAL_CORE))
from iap_kbm_core import run_core, __version__
if __version__ != _CORE_VERSION:
    raise RuntimeError('Core version mismatch: ' + __version__)

ROOT = _HERE.parents[1]
PM = json.loads((ROOT / 'assets' / 'pathmap.json').read_text(encoding='utf-8'))
PLUGIN_VERSION = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
PATHMAP_VERSION = PM.get('pathmap_version', '1.0.0')
ORCH_ROOT = PM['orchestrator_root'].strip('/')
SKILLS = {
    'reconstruction': 'web-application-reconstruction-analyzer',
    'architecture': 'web-platform-architecture-designer',
    'composition': 'web-component-composition-designer',
    'integration': 'web-bff-api-integration-designer',
    'evolution': 'web-evolution-planner',
    'handoff': 'web-development-handoff'}
ORDER = ['reconstruction', 'architecture', 'composition', 'integration', 'evolution', 'handoff']
GATES = {'reconstruction': 'G1', 'architecture': 'G2', 'composition': 'G3', 'integration': 'G4', 'evolution': 'G5', 'handoff': 'G6'}
SCENARIOS = {
    'greenfield': ['architecture', 'composition', 'integration', 'handoff'],
    'brownfield': ['reconstruction', 'architecture', 'composition', 'integration', 'handoff'],
    'evolution': ['reconstruction', 'architecture', 'composition', 'integration', 'evolution', 'handoff']}


def init_args(p):
    p.add_argument('--scenario', required=True, type=str.lower, choices=sorted(SCENARIOS))


def build_plan(a):
    chosen = [t for t in ORDER if t in SCENARIOS[a.scenario]]
    tasks, prev = [], 'G0'
    for t in chosen:
        tid = 'T%02d' % (ORDER.index(t) + 1)
        tasks.append({'id': tid, 'skill': SKILLS[t], 'gate': GATES[t],
                      'depends_on': [tasks[-1]['id']] if tasks else [], 'requires_gates': [prev], 'outputs': []})
        prev = GATES[t]
    gates = [{'id': 'G0', 'title': 'G0 alcance y fuentes', 'after': [], 'proposal': 'optional', 'requires': []}]
    for t in ORDER:
        e = {'id': GATES[t], 'title': GATES[t], 'after': [x['id'] for x in tasks if x['gate'] == GATES[t]],
             'proposal': 'optional', 'requires': []}
        if t not in chosen:
            e['omitted'] = {'justification': 'omitido por el escenario ' + a.scenario}
        gates.append(e)
    return {'tasks': tasks, 'gates': gates}


def init_meta(a):
    return {'scenario': a.scenario}


def build_scope(a):
    return {'schema_version': '2.0', 'sources': [],
            'missing_sources': ['Agregar fuentes aprobadas (DSP/SSP, KB, repositorios) antes de aprobar G0']}


def approve_checks(r, gate):
    """G0 sólo se aprueba con fuentes completas y sin missing_sources en scope.yaml (PyYAML)."""
    if gate != 'G0':
        return
    try:
        import yaml
    except ImportError:
        run_core.fail('PyYAML es necesario para aprobar G0: python -m pip install PyYAML')
    f = r.f('scope.yaml')
    if not f.is_file():
        run_core.fail('falta scope.yaml; G0 no se puede aprobar')
    m = yaml.safe_load(f.read_text(encoding='utf-8')) or {}
    src = m.get('sources')
    if not isinstance(src, list) or not src or not all(isinstance(x, str) and x.strip() for x in src):
        run_core.fail('G0 requiere sources completas en scope.yaml')
    if m.get('missing_sources'):
        run_core.fail('G0 bloqueado: hay missing_sources pendientes en scope.yaml')


def gate_files(run, gid):
    """Entregables del gate: documentos del pathmap (`output_files`) de las skills de sus tareas, más sus outputs."""
    run_id = run.run.get('run_id')
    design = run.ws / PM['deliverable_root'].format(run_id=run_id).strip('/')
    targets = []
    for t in run.plan['tasks']:
        if t['gate'] == gid:
            targets += [(design / rel, None) for rel, sk in PM['output_files'].items() if sk == t['skill']]
            targets += [(run.ws / o['path'], None) for o in t.get('outputs', [])]
    return run_core.okf_collect(targets)


SPEC = {
    'plugin': 'web-platform-design',
    'plugin_version': PLUGIN_VERSION,
    'pathmap_version': PATHMAP_VERSION,
    'orchestrator_root': ORCH_ROOT,
    'build_plan': build_plan,
    'init_args': init_args,
    'init_meta': init_meta,
    'build_scope': build_scope,
    'approve_checks': approve_checks,
    'gate_files': gate_files,
    'require_review': True,
    'gate_evidence': 'file',
}

if __name__ == '__main__':
    run_core.main(SPEC)
