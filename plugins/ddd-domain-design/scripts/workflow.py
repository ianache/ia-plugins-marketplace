#!/usr/bin/env python3
"""Control local y auditable del run de ddd-domain-design (G0-G4) con el núcleo común STD-RUN-001 (run_core.py). Requiere PyYAML."""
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
from validate_pathmap import resolve, verify, data

SKILLS = ['ddd-domain-discovery', 'ddd-bounded-context-designer', 'ddd-context-map-designer', 'ddd-tactical-model-designer', 'ddd-domain-event-designer', 'ddd-domain-contract-validator']
ORCH = 'ddd-design-orchestrator'
GATES = ['G0', 'G1', 'G2', 'G3', 'G4']
# (id, título, skill, dependencias, entregable, gate de cierre). El gate de entrada es siempre el gate previo.
TASKS = [('T01', 'Domain discovery', SKILLS[0], [], 'domain-discovery.md', 'G1'), ('T02', 'Bounded contexts', SKILLS[1], ['T01'], 'bounded-contexts.md', 'G1'),
         ('T03', 'Context map', SKILLS[2], ['T02'], 'context-map.md', 'G1'), ('T04', 'Tactical model', SKILLS[3], ['T02', 'T03'], 'tactical-model.md', 'G2'),
         ('T05', 'Domain events', SKILLS[4], ['T03', 'T04'], 'domain-events.md', 'G2'), ('T06', 'Contract validation', SKILLS[5], ['T03', 'T04', 'T05'], 'domain-design-contract.yaml', 'G3'),
         ('T07', 'Pack consolidation', ORCH, ['T06'], 'domain-design-pack.md', 'G4')]
EXTRA_OUTPUTS = {'T06': ['CFR-domain-validation.md']}
PLUGIN_VERSION = json.loads((pathlib.Path(__file__).resolve().parents[1] / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
PATTERNS = {'partnership', 'shared-kernel', 'customer-supplier', 'conformist', 'anticorruption-layer', 'acl', 'open-host-service', 'ohs', 'published-language', 'separate-ways', 'big-ball-of-mud'}


def _out(ws, name):
    """Entregable resuelto por pathmap: tipo OKF esperado (si lo hay), nombre y ruta relativa al workspace."""
    return {'type': data().get('typed_outputs', {}).get(name) or name, 'name': name, 'path': resolve(ws, name, name).relative_to(pathlib.Path(ws).resolve()).as_posix()}


def init_args(p):
    p.add_argument('--scope', required=True)


def build_plan(a):
    ws = a.workspace; by = {z[0]: z for z in TASKS}; tasks = []
    for tid, title, skill, deps, out, gate in TASKS:
        outs = [_out(ws, o) for o in [out] + EXTRA_OUTPUTS.get(tid, [])]
        tasks.append({'id': tid, 'title': title, 'skill': skill, 'depends_on': deps, 'requires_gates': [GATES[GATES.index(gate) - 1]], 'gate': gate,
                      'inputs': ['scope.yaml'] if not deps else [by[d][4] for d in deps], 'outputs': outs, 'acceptance': ['source-references-present', 'reviewed-output-present'], 'priority': 'high'})
    gates = [{'id': g, 'title': g, 'after': [t['id'] for t in tasks if t['gate'] == g], 'requires': [GATES[i - 1]] if i else [], 'proposal': 'optional'} for i, g in enumerate(GATES)]
    return {'tasks': tasks, 'gates': gates}


def build_scope(a):
    return {'schema_version': '2.0', 'scope_ref': a.scope, 'sources': [], 'missing_sources': ['Add approved DSP/SSP and KB references before G0 approval']}


def init_meta(a): return {'scope_ref': a.scope, 'mode': 'PLAN_ONLY'}


def approve_checks(r, gate):
    if gate == 'G0':
        s = run_core._load(r.f('scope.yaml'))
        if not s.get('sources') or s.get('missing_sources'): run_core.fail('scope sources incomplete')


def task_checks(r, t, to):
    errs = []
    for o in t['outputs']:
        try: verify(r.ws, o['name'], r.ws / o['path'])
        except ValueError as ex: errs.append(str(ex))
    return errs


def gate_files(r, gid):
    """Archivos exactos que declara cada tarea del gate; lo que un gate posterior vuelve a producir se promueve allí."""
    ix = lambda g: GATES.index(g)
    later = {o['path'] for t in r.plan['tasks'] if ix(t['gate']) > ix(gid) for o in t['outputs']}
    return run_core.okf_collect([(r.ws / o['path'], None) for t in r.plan['tasks'] if t['gate'] == gid for o in t['outputs'] if o['path'] not in later])


def check_extra(r):
    out = [] if r.run.get('pathmap_version') == data()['pathmap_version'] else ['pathmap version mismatch']
    for t in r.plan['tasks']:
        for o in t['outputs']:
            if o['path'] != resolve(r.ws, o['name'], o['name']).relative_to(r.ws).as_posix(): out.append('output pathmap mismatch: ' + o['name'])
    return out


def _norm(x): return str(x).strip().lower().replace('_', '-').replace(' ', '-')


def validate_contract(r, a):
    c = run_core._load(a.file)
    if not isinstance(c, dict): run_core.fail('contract must be mapping')
    for key in ('schema_version', 'run_id', 'source_refs', 'bounded_contexts', 'context_relationships', 'aggregates', 'entities', 'value_objects', 'domain_events', 'integration_contract_candidates', 'approval'):
        if key not in c: run_core.fail('missing contract key: ' + key)
    ids = [x['id'] for x in c['bounded_contexts']]
    if len(ids) != len(set(ids)): run_core.fail('duplicate context IDs')
    for x in c['aggregates']:
        if x.get('bounded_context_id') not in ids: run_core.fail('aggregate without owning context')
    for rel in c['context_relationships']:
        if rel.get('upstream') not in ids or rel.get('downstream') not in ids: run_core.fail('relationship has unknown context')
        if _norm(rel.get('pattern')) not in PATTERNS: run_core.fail('unknown relationship pattern: ' + str(rel.get('pattern')))
    for kind in ('entities', 'value_objects', 'domain_events'):
        for x in c[kind]:
            if not isinstance(x, dict) or x.get('bounded_context_id') not in ids: run_core.fail(kind + ' item without owning context')
    ap = c['approval']
    if not isinstance(ap, dict) or ap.get('status') not in ('PENDING', 'APPROVED', 'REJECTED'): run_core.fail('invalid approval status')
    if ap['status'] == 'APPROVED':
        if not ap.get('actor') or not ap.get('evidence'): run_core.fail('APPROVED requires actor and evidence')
        if r.gstat('G3') != 'APPROVED': run_core.fail('APPROVED contract but gate G3 is not approved')
    print('contract valid (structure, patterns, ownership, approval); not a semantic review')


def _adapt_legacy(p, g):
    tasks, gates, meta = run_core._adapt_family_a(p, g)
    for t in tasks:
        for o in t['outputs']: o['name'] = o['type']; o['type'] = data().get('typed_outputs', {}).get(o['name']) or o['name']
    return tasks, gates, meta


def _contract_args(p): p.add_argument('--file', required=True)


SPEC = {'plugin': 'ddd-domain-design', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': data()['pathmap_version'], 'orchestrator_root': data()['orchestrator_root'],
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'build_scope': build_scope, 'approve_checks': approve_checks, 'task_checks': task_checks,
        'gate_files': gate_files, 'check_extra': check_extra, 'require_review': True, 'legacy': 'family-b', 'legacy_adapt': _adapt_legacy, 'extra_commands': {'validate-contract': (_contract_args, validate_contract)}}

if __name__ == '__main__':
    run_core.main(SPEC)
