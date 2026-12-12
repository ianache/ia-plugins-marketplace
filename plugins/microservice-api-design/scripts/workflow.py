#!/usr/bin/env python3
"""Control local y auditable del run de microservice-api-design (G0-G4) con el núcleo común STD-RUN-001 (run_core.py). Requiere PyYAML."""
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
from validate_pathmap import resolve, resolve_openapi, load_map, validate

SKILLS = ['microservice-reconstruction-analyzer', 'microservice-boundary-architecture-designer', 'api-integration-contract-designer', 'microservice-functionality-designer', 'microservice-evolution-planner', 'microservice-codebase-handoff']
GATES = ['G0', 'G1', 'G2', 'G3', 'G4']
PLUGIN_VERSION = json.loads((pathlib.Path(__file__).resolve().parents[1] / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
# (id, título, skill, dependencias, entregable, gate de ENTRADA). El gate que cierra la tarea es el siguiente.
SCENARIOS = {
 'greenfield':[
 ('T01','Service boundaries',SKILLS[1],[],'to-be/service-boundaries.md','G0'),
 ('T02','Architecture To-Be',SKILLS[1],['T01'],'to-be/service-architecture.md','G0'),
 ('T03','API/integration contracts',SKILLS[2],['T02'],'to-be/api-integration-design.md','G1'),
 ('T03C','C4 architecture view',SKILLS[1],['T02'],'docs/c4-architecture.md','G1'),
 ('T03E','Event contracts',SKILLS[2],['T03'],'events/event-contracts.md','G1'),
 ('T03F','Functionality design FDT',SKILLS[3],['T03','T03C','T03E'],'functionalities/fdt-manifest.yaml','G2'),
 ('T04','Evolution assessment (N/A documented)',SKILLS[4],['T03F'],'evolution/impact-analysis.md','G2'),
 ('T05','Codebase handoff',SKILLS[5],['T04'],'handoff/codebase-handoff.yaml','G3')],
 'brownfield':[
 ('T01','As-Is reconstruction',SKILLS[0],[],'as-is/architecture-reconstruction.md','G0'),
 ('T02','Boundary reconciliation',SKILLS[1],['T01'],'to-be/service-boundaries.md','G0'),
 ('T03','Architecture assessment',SKILLS[1],['T02'],'to-be/service-architecture.md','G1'),
 ('T03C','C4 architecture view',SKILLS[1],['T03'],'docs/c4-architecture.md','G1'),
 ('T04','Contract inventory',SKILLS[2],['T03'],'to-be/api-integration-design.md','G1'),
 ('T04E','Event contracts',SKILLS[2],['T04'],'events/event-contracts.md','G1'),
 ('T04F','Functionality design FDT',SKILLS[3],['T04','T03C','T04E'],'functionalities/fdt-manifest.yaml','G2'),
 ('T05','Documentation-only impact',SKILLS[4],['T04F'],'evolution/impact-analysis.md','G2'),
 ('T06','KB/codebase reconciliation handoff',SKILLS[5],['T05'],'handoff/codebase-handoff.yaml','G3')],
 'evolution':[
 ('T01','As-Is reconstruction',SKILLS[0],[],'as-is/architecture-reconstruction.md','G0'),
 ('T02','Service boundary evolution',SKILLS[1],['T01'],'to-be/service-boundaries.md','G0'),
 ('T03','Architecture To-Be',SKILLS[1],['T02'],'to-be/service-architecture.md','G1'),
 ('T03C','C4 architecture view',SKILLS[1],['T03'],'docs/c4-architecture.md','G1'),
 ('T04','API/integration evolution',SKILLS[2],['T03'],'to-be/api-integration-design.md','G1'),
 ('T04E','Event contracts',SKILLS[2],['T04'],'events/event-contracts.md','G1'),
 ('T04F','Functionality design FDT',SKILLS[3],['T04','T03C','T04E'],'functionalities/fdt-manifest.yaml','G2'),
 ('T05','Impact and migration',SKILLS[4],['T04F'],'evolution/impact-analysis.md','G2'),
 ('T06','Codebase handoff',SKILLS[5],['T05'],'handoff/codebase-handoff.yaml','G3')]
}


def _closing(entry): return GATES[GATES.index(entry) + 1]


def check_workspace_root(ws):
    # design/ debe colgar de la raíz del proyecto, no del árbol de control (campo orchestrator_root de pathmap.json)
    ctl = pathlib.PurePosixPath(load_map()['orchestrator_root']).parts[:2]; parts = ws.parts
    for i in range(len(parts) - len(ctl) + 1):
        if tuple(x.lower() for x in parts[i:i + len(ctl)]) == tuple(x.lower() for x in ctl):
            run_core.fail('workspace_root no puede estar dentro de ' + '/'.join(ctl) + '/ (zona de control); use la raíz del proyecto, p. ej. --workspace .')


def init_args(p):
    p.add_argument('--scope', required=True); p.add_argument('--scenario', choices=sorted(SCENARIOS), required=True)
    p.add_argument('--codebase-service', help='carpeta del servicio dentro de codebase/ si difiere del id')
    p.add_argument('--service', required=True, help='id del microservicio; destino design/microservices/<servicio>/')


def _rel(ws, p): return pathlib.Path(p).resolve().relative_to(pathlib.Path(ws).resolve()).as_posix()


def build_plan(a):
    ws = pathlib.Path(a.workspace).resolve(); check_workspace_root(ws); pm = load_map(); specs = SCENARIOS[a.scenario]
    try:
        def path_of(out): return resolve(ws, pm['output_files'][out], pathlib.Path(out).name, a.service, a.codebase_service)
        tasks = []
        for tid, title, skill, deps, out, entry in specs:
            outs = [{'type': pm['output_files'][out], 'path': _rel(ws, path_of(out))}]
            tasks.append({'id': tid, 'title': title, 'skill': skill, 'depends_on': deps, 'requires_gates': [entry], 'gate': _closing(entry),
                          'inputs': ['scope.yaml'] if not deps else [_rel(ws, path_of(next(z[4] for z in specs if z[0] == d))) for d in deps],
                          'outputs': outs, 'acceptance': ['source-references-present', 'reviewed-output-present', 'pathmap-valid'], 'priority': 'high'})
        if a.scenario in pm['openapi']['scenarios']:
            oas = _rel(ws, resolve_openapi(ws, a.service, a.codebase_service))
            for x in tasks:
                if x['skill'] == SKILLS[2]: x['outputs'].append({'type': 'OPENAPI', 'path': oas}); x['openapi_output'] = oas
    except ValueError as ex: run_core.fail(str(ex))
    gates = [{'id': g, 'title': g, 'after': [t['id'] for t in tasks if t['gate'] == g], 'requires': [GATES[i - 1]] if i else [], 'proposal': 'optional'} for i, g in enumerate(GATES)]
    return {'tasks': tasks, 'gates': gates}


def build_scope(a):
    return {'schema_version': '2.0', 'scope_ref': a.scope, 'scenario': a.scenario, 'sources': [], 'missing_sources': ['Add approved DSP/SSP and KB references before G0 approval']}


def init_meta(a): return {'scope_ref': a.scope, 'scenario': a.scenario, 'service': a.service, 'codebase_service': a.codebase_service, 'mode': 'PLAN_ONLY'}


def approve_checks(r, gate):
    if gate == 'G0':
        s = run_core._load(r.f('scope.yaml'))
        if not s.get('sources') or s.get('missing_sources'): run_core.fail('scope sources incomplete')
    if gate == 'G4':
        validate_handoff(next(r.ws / o['path'] for t in r.plan['tasks'] for o in t['outputs'] if pathlib.Path(o['path']).name == 'codebase-handoff.yaml'))


def task_checks(r, t, to):
    errs = [('required outputs missing/empty: ' + o['path']) for o in t['outputs'] if not ((r.ws / o['path']).is_file() and (r.ws / o['path']).stat().st_size > 0)]
    if to == 'DONE' and not errs and t['skill'] == 'microservice-functionality-designer':
        from fdt_validate import validate_manifest
        errs += ['FDT validation failed: ' + i for i in validate_manifest(next(r.ws / o['path'] for o in t['outputs'] if pathlib.Path(o['path']).name == 'fdt-manifest.yaml'))]
    return errs


def gate_files(r, gid):
    """Archivos exactos que declara cada tarea del gate; lo que un gate posterior vuelve a producir se promueve allí."""
    ix = GATES.index; later = {o['path'] for t in r.plan['tasks'] if ix(t['gate']) > ix(gid) for o in t['outputs']}
    return run_core.okf_collect([(r.ws / o['path'], None) for t in r.plan['tasks'] if t['gate'] == gid for o in t['outputs'] if o['path'] not in later])


def check_extra(r):
    out = [] if r.run.get('pathmap_version') == load_map()['version'] else ['pathmap version mismatch']; m = r.run.get('meta') or {}
    for t in r.plan['tasks']:
        for o in t['outputs']:
            try:
                if o['path'] == t.get('openapi_output'):
                    if (r.ws / o['path']).resolve() != resolve_openapi(r.ws, m.get('service'), m.get('codebase_service')): out.append('openapi output not at codebase path')
                else: validate(r.ws, o['type'], r.ws / o['path'], m.get('service'), m.get('codebase_service'))
            except ValueError as ex: out.append(str(ex))
    return out


def _adapt_legacy(p, g):
    """Plan anterior: salidas como rutas absolutas y `gate` = gate de entrada."""
    ws = p.get('workspace_root'); tasks = []
    for t in p['tasks']:
        outs = [{'type': 'OPENAPI' if o == t.get('openapi_output') else t['document_type'], 'path': run_core._rel_ws(o, ws)} for o in t['outputs']]
        tasks.append({'id': t['id'], 'title': t.get('title'), 'skill': t['skill'], 'depends_on': t['depends_on'], 'requires_gates': [t['gate']], 'gate': _closing(t['gate']), 'outputs': outs,
                      **({'openapi_output': run_core._rel_ws(t['openapi_output'], ws)} if t.get('openapi_output') else {})})
    gates = [{'id': x, 'title': x, 'after': [t['id'] for t in tasks if t['gate'] == x], 'requires': [GATES[i - 1]] if i else [], 'proposal': 'optional'} for i, x in enumerate(GATES)]
    return tasks, gates, {k: p.get(k) for k in ('scenario', 'service', 'codebase_service', 'scope_ref') if p.get(k) is not None}


def validate_handoff(path):
    data=run_core._load(path)
    if not isinstance(data,dict) or not isinstance(data.get('handoff'),dict): run_core.fail('missing handoff mapping')
    h=data['handoff']
    for key in ('service_id','scenario','knowledge_base','source_repository','architecture','artifacts','controls'):
        if not h.get(key): run_core.fail('handoff missing '+key)
    if h['scenario'] not in SCENARIOS: run_core.fail('unknown handoff scenario')
    kb=h['knowledge_base']; repo=h['source_repository']
    if not kb.get('target','').startswith('codebase/'): run_core.fail('KB target must be codebase/<service>')
    for key in ('project','target_branch','source_ref','source_commit'):
        if not repo.get(key): run_core.fail('repository missing '+key)
    if not h['architecture'].get('adr_refs'): run_core.fail('ADR references required')
    if not isinstance(h['artifacts'],list) or not h['artifacts']: run_core.fail('artifacts required')
    for artifact in h['artifacts']:
        for key in ('id','source','target','action','validation'):
            if not artifact.get(key): run_core.fail('artifact missing '+key)
        if pathlib.PurePosixPath(artifact['target']).is_absolute() or '..' in pathlib.PurePosixPath(artifact['target']).parts: run_core.fail('unsafe target path')
    if h['controls'].get('require_human_approval') is not True: run_core.fail('human approval required')
    print('handoff structurally valid; ADR compliance and external approvals NOT verified')

def validate_contract(r, a):
    c=run_core._load(a.file)
    if not isinstance(c,dict): run_core.fail('contract must be mapping')
    for key in ('schema_version','source_refs','bounded_contexts','services','api_contracts','integration_contracts'):
        if key not in c: run_core.fail('missing contract key: '+key)
    bc={x['id'] for x in c['bounded_contexts']}; service_ids={x['id'] for x in c['services']}
    if len(service_ids)!=len(c['services']): run_core.fail('duplicate service IDs')
    for s in c['services']:
        if not s.get('bounded_context_ids') or any(x not in bc for x in s['bounded_context_ids']): run_core.fail('service with invalid BC ownership')
    for kind in ('api_contracts','integration_contracts'):
        for x in c[kind]:
            if x.get('service_id') not in service_ids: run_core.fail(kind+' references unknown service')
    print('service contract structurally valid (not semantic approval)')

def _contract_args(p): p.add_argument('--file', required=True)


def _handoff_cmd(r, a): validate_handoff(a.file)


SPEC = {'plugin': 'microservice-api-design', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': load_map()['version'], 'orchestrator_root': load_map()['orchestrator_root'],
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'build_scope': build_scope, 'approve_checks': approve_checks, 'task_checks': task_checks,
        'gate_files': gate_files, 'check_extra': check_extra, 'require_review': True, 'legacy': 'family-b', 'legacy_adapt': _adapt_legacy,
        'extra_commands': {'validate-contract': (_contract_args, validate_contract), 'validate-handoff': (_contract_args, _handoff_cmd)}}

if __name__ == '__main__':
    run_core.main(SPEC)
