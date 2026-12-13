#!/usr/bin/env python3
"""Control local del run de architecture-design (G0-G6) con el núcleo común STD-RUN-001 (run_core.py).
Planifica por escenario, persiste estado de tareas y gates y hace cumplir el orden. Nunca ejecuta skills ni aprueba un gate por su cuenta. Requiere PyYAML."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # funciona también con python -I
# Core distribution: certified wheel, isolated cache, no Git checkout.
import os, shutil, subprocess, tempfile, hashlib, urllib.request, time, sysconfig
import importlib.metadata as metadata
_CORE_VERSION = '0.3.1'
_CORE_URL = 'https://github.com/ianache/ia-plugins-marketplace/releases/download/core-v' + _CORE_VERSION
_WHEEL = 'iap_kbm_core-' + _CORE_VERSION + '-py3-none-any.whl'
_CORE_DIR = pathlib.Path.home() / '.iap_kbm' / 'core' / _CORE_VERSION / (sysconfig.get_platform() + '-' + sys.implementation.cache_tag)

def _installed_matches():
    try:
        return metadata.version('iap-kbm-core') == _CORE_VERSION
    except metadata.PackageNotFoundError:
        return False

def _load_core():
    local = pathlib.Path(__file__).resolve().parents[2] / 'scripts' / 'iap_kbm_core'
    if (local / 'iap_kbm_core' / 'workflow_base.py').is_file():
        sys.path.insert(0, str(local))
    elif _installed_matches():
        pass
    else:
        def valid():
            return (_CORE_DIR / '.complete').is_file() and (_CORE_DIR / 'iap_kbm_core' / 'run_core.py').is_file()
        if not valid():
            _CORE_DIR.parent.mkdir(parents=True, exist_ok=True)
            lock = _CORE_DIR.with_name(_CORE_DIR.name + '.lock')
            deadline = time.monotonic() + 300
            while True:
                try:
                    lock.mkdir()
                    break
                except FileExistsError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError('Core installation lock timeout: ' + str(lock))
                    time.sleep(0.5)
            try:
                if not valid():
                    with tempfile.TemporaryDirectory(dir=_CORE_DIR.parent) as tmp:
                        tmp = pathlib.Path(tmp)
                        for name in (_WHEEL, 'SHA256SUMS'):
                            with urllib.request.urlopen(_CORE_URL + '/' + name, timeout=60) as response:
                                (tmp / name).write_bytes(response.read())
                        hashes = {line.split()[1].lstrip('*'): line.split()[0] for line in (tmp / 'SHA256SUMS').read_text().splitlines() if len(line.split()) == 2}
                        if hashlib.sha256((tmp / _WHEEL).read_bytes()).hexdigest() != hashes.get(_WHEEL):
                            raise RuntimeError('Core wheel checksum mismatch')
                        target = tmp / 'installed'
                        subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--target', str(target), str(tmp / _WHEEL)], check=True, capture_output=True, text=True, timeout=240)
                        subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import iap_kbm_core as c; from iap_kbm_core import run_core; assert c.__version__ == sys.argv[2]', str(target), _CORE_VERSION], check=True, timeout=60)
                        (target / '.complete').write_text(_CORE_VERSION)
                        if _CORE_DIR.exists():
                            shutil.rmtree(_CORE_DIR)
                        target.rename(_CORE_DIR)
            finally:
                lock.rmdir()
        sys.path.insert(0, str(_CORE_DIR))
    from iap_kbm_core import run_core, __version__
    if __version__ != _CORE_VERSION:
        raise RuntimeError('Core version mismatch: ' + __version__)
    return run_core
run_core = _load_core()

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
PATHMAP = json.loads((PLUGIN / 'assets' / 'pathmap.json').read_text(encoding='utf-8-sig'))
PLUGIN_VERSION = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
from iap_kbm_core.workflow_base import WorkflowDefinition, validate_manifest, workspace_file, promotion_owner
DEFINITION = WorkflowDefinition.load(PLUGIN / 'assets' / 'workflow.yaml', PATHMAP)
PREFIX = 'architecture-'
GATE_OF = {t['skill'][len(PREFIX):]: t['gate'] for t in DEFINITION.tasks.values()}
OPTIONAL = {t['skill'][len(PREFIX):] for t in DEFINITION.tasks.values() if t.get('optional')}
SCENARIOS = {name: [DEFINITION.tasks[k]['skill'][len(PREFIX):] for k in keys]
             for name, keys in DEFINITION.scenarios.items()}
ALIASES = DEFINITION.aliases
GATES = [DEFINITION.data['entry_gate']] + list(GATE_OF.values())
MANIFEST_KEYS = ('producer', 'inputs', 'outputs', 'sources', 'open_questions', 'gate', 'status')
ROUTES = {k: './' + v for k, v in PATHMAP['document_types'].items()}  # fuente única: assets/pathmap.json


def _scenario(name): return ALIASES.get(name, name)


def declared_outputs(skill):
    """Salidas de una tarea: un tipo OKF por skill, con la carpeta que le asigna el pathmap (fuente única)."""
    return [{'type': t, 'path': PATHMAP['document_types'][t]} for t in PATHMAP['skill_outputs'].get(skill, [])]


def init_args(p):
    p.add_argument('--scenario', required=True, choices=sorted(list(SCENARIOS) + list(ALIASES)))


def build_plan(a):
    return DEFINITION.build_plan(a.scenario)


def init_meta(a):
    sc = _scenario(a.scenario); ws = pathlib.Path(a.workspace).resolve(); design = ws / 'architecture'
    (design / 'adrs').mkdir(parents=True, exist_ok=True); (design / 'asrs').mkdir(exist_ok=True)
    omissions = [{'gate': GATE_OF[n], 'skill': PREFIX + n, 'justification': None} for n in GATE_OF if n in OPTIONAL and n not in SCENARIOS[sc]]
    return {'scenario': sc, 'design_path': 'architecture', 'document_type_paths': ROUTES, 'omissions': omissions,
            'routing_policy': 'el orchestrator provee el enrutamiento por artefacto; tipos desconocidos se bloquean; solo override explícito del usuario'}


def build_scope(a):
    return {'schema_version': '2.0', 'scenario': _scenario(a.scenario), 'sources': [], 'adr_refs': [], 'missing_sources': ['Add approved sources before G0 approval']}


# ---- salidas por manifiesto ----
def _manifests(r, tid):
    """Manifiestos de salida (JSON) de la tarea: el aportado en este comando y los ya copiados al run; el último vigente al final."""
    out = []
    for e in r.ledger['tasks'][tid]['evidence']:
        if str(e.get('path', '')).endswith('.json') and (r.dir / e['path']).is_file(): out.append(r.dir / e['path'])
    for s in r.pending_evidence:
        p = pathlib.Path(s); p = p if p.is_absolute() else r.ws / p
        if p.is_file() and p.suffix == '.json': out.append(p)
    return out


def _load_manifest(p):
    try: m = json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError): return None
    return m if isinstance(m, dict) and 'producer' in m else None


def task_checks(r, t, to):
    ms = [m for m in map(_load_manifest, _manifests(r, t['id'])) if m is not None]
    if not ms: return ['se requiere un output-manifest.json (JSON con %s) como evidencia' % ', '.join(MANIFEST_KEYS)]
    m = ms[-1]; errs = ['el manifiesto no declara: ' + k for k in MANIFEST_KEYS if k not in m]
    if m.get('producer') != t['skill']: errs.append('producer del manifiesto no coincide con la skill de la tarea')
    if m.get('gate') != t['gate']: errs.append('gate del manifiesto no coincide con el gate de la tarea')
    return errs + validate_manifest(m, t, r.ws)


def _outs(r, t):
    ms = [m for m in map(_load_manifest, _manifests(r, t['id'])) if m is not None]
    if not ms: return
    for o in ms[-1].get('outputs') or []:
        o = o.get('path') if isinstance(o, dict) else o
        if not isinstance(o, str): continue
        yield workspace_file(r.ws, o)


def gate_files(r, gid):
    """Archivos OKF que declaran, en el último manifiesto de cada tarea del gate, sus `outputs`; lo que un gate posterior vuelve a producir se promueve allí."""
    files = [f for t in r.plan['tasks'] if t['gate'] == gid for f in _outs(r, t)
             if promotion_owner(r.plan, run_core.okf_meta(f)[0]) == gid]
    return run_core.okf_collect([(f, None) for f in files])


def produced(r, gid):
    return run_core.okf_collect([(f, None) for t in r.plan['tasks'] if t['gate'] == gid for f in _outs(r, t)], None, None)


from iap_kbm_core.extensions import ValidatorRegistry, ValidationContext, ValidationIssue

VALIDATORS = ValidatorRegistry()


def scope_complete(context):
    if not context.scope.get('sources') or context.scope.get('missing_sources'):
        return (ValidationIssue('scope-incomplete', 'scope sources incomplete'),)
    return ()


VALIDATORS.register('architecture.scope-complete', scope_complete)


def approve_checks(r, gate):
    if gate == 'G0':
        s = run_core._load(r.f('scope.yaml'))
        issues = VALIDATORS.validate(['architecture.scope-complete'], ValidationContext(gate, r.plan, s))
        if issues: run_core.fail('; '.join(i.message for i in issues))
    elif gate == 'G6' and any(not o.get('justification') for o in r.run['meta'].get('omissions', [])):
        run_core.fail('omitted conditional gates need a justification (justify-omission)')


def check_extra(r):
    out = [] if r.run.get('pathmap_version') == PATHMAP['pathmap_version'] else ['versión de pathmap distinta de ' + PATHMAP['pathmap_version']]
    if r.run['meta'].get('scenario') not in SCENARIOS: out.append('escenario desconocido')
    for t in r.plan['tasks']:
        n = t['skill'][len(PREFIX):] if t['skill'].startswith(PREFIX) else ''
        if n not in GATE_OF: out.append('skill desconocida: ' + t['skill'])
        elif t['gate'] != GATE_OF[n]: out.append('el gate no coincide con la skill: ' + t['id'])
        if t['skill'] not in PATHMAP['skill_outputs']: out.append('skill sin salidas declaradas en el pathmap: ' + t['skill'])
    for skill, types in PATHMAP['skill_outputs'].items():
        for typ in types:
            if typ not in PATHMAP['document_types']: out.append('tipo sin carpeta en el pathmap: %s (%s)' % (typ, skill))
    return out


def _scope_parser(p):
    p.add_argument('--source', action='append', required=True)
    p.add_argument('--adr-ref', action='append', default=[])


def _set_scope(r, a):
    if r.gstat('G0') not in ('PENDING', 'PROPOSED', 'REOPENED'):
        run_core.fail('reopen G0 before changing scope')
    sources = []
    for value in a.source:
        p = workspace_file(r.ws, value)
        if not p.is_file():
            run_core.fail('scope source missing: ' + value)
        sources.append(p.relative_to(r.ws).as_posix())
    scope = run_core._load(r.f('scope.yaml'))
    scope.update(sources=sources, adr_refs=a.adr_ref, missing_sources=[])
    run_core._save(r.f('scope.yaml'), scope)
    r.event(scope_updated=True)


def _justify_parser(p):
    p.add_argument('--gate', required=True); p.add_argument('--text', required=True)


def _justify(r, a):
    o = next((x for x in r.run['meta'].get('omissions', []) if x['gate'] == a.gate), None)
    if not o: run_core.fail('el gate no es un gate condicional omitido en este escenario')
    if not str(a.text or '').strip(): run_core.fail('justification required')
    o['justification'] = a.text.strip(); r.save('run'); r.event(gate=a.gate, omission_justified=True); print('omission of', a.gate, 'justified')


# ---- migración de runs anteriores (state.json + execution-plan.json) ----
_LEGACY_FILES = ('execution-plan.json', 'state.json', 'scope-manifest.json', 'routing-contracts.json')
_TMAP = {'NEEDS_REVIEW': 'IN_REVIEW', 'READY': 'PENDING'}


def _legacy_reader(d, ws, spec=None):
    p, s, sc, rc = (json.loads((d / n).read_text(encoding='utf-8-sig')) for n in _LEGACY_FILES)
    gates = list(s['gates'])
    tasks = [{'id': t['id'], 'skill': t['skill'], 'depends_on': t['depends_on'], 'requires_gates': [t['entry_gate']], 'gate': t['gate'], 'optional': t.get('optional', False), 'outputs': []} for t in p['tasks']]
    pg = [{'id': g, 'title': g, 'after': [t['id'] for t in tasks if t['gate'] == g], 'requires': [gates[i - 1]] if i else [], 'proposal': 'optional'} for i, g in enumerate(gates)]
    led = {'schema_version': run_core.SCHEMA, 'tasks': {}, 'history': []}
    for e in s['tasks']:
        mf = [h['manifest'] for h in e['history'] if h.get('manifest')]
        led['tasks'][e['id']] = {'status': _TMAP.get(e['status'], e['status']), 'execution_id': None, 'evidence': [{'source': m} for m in dict.fromkeys(mf)], 'at_risk': e.get('at_risk'),
                                 'updated_at': (e['history'][-1]['at'] if e['history'] else run_core.now()), **({'previous_attempts': e['attempt']} if e.get('attempt') else {})}
        for h in e['history']:
            led['history'].append({'task': e['id'], 'from': _TMAP.get(h['from'], h['from']), 'to': _TMAP.get(h['to'], h['to']), 'at': h['at'], 'actor': h.get('actor'), 'reason': h.get('reason')})
    gs = {}
    for k, x in s['gates'].items():
        if x['status'] == 'approved':
            gs[k] = {'status': 'APPROVED', 'proposal': None, 'decision': {'actor': x['approver'], 'evidence': x['evidence'], 'at': x['decided_at'], 'actor_authenticated_by_script': False}, 'artifacts': x.get('artifacts') or [], 'at_risk': x.get('at_risk')}
        else: gs[k] = {'status': 'REOPENED' if x.get('reopened') else 'PENDING', 'proposal': None, 'decision': None, 'artifacts': [], 'at_risk': None}
        for k2 in ('reopened', 'risk_accepted'):
            if x.get(k2): gs[k][k2] = x[k2]
    meta = {'scenario': p['scenario'], 'design_path': 'architecture', 'document_type_paths': rc.get('document_type_paths') or ROUTES, 'omissions': s.get('omissions') or [], 'routing_policy': rc.get('policy')}
    scope = dict(sc, schema_version='2.0')
    return ({'schema_version': run_core.SCHEMA, 'run_id': p['run_id'], 'revision': 0, 'scenario': p['scenario'], 'tasks': tasks, 'gates': pg}, led, gs, meta, rc.get('pathmap_version') or PATHMAP['pathmap_version'], None, scope)


SPEC = {'plugin': 'architecture-design', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': PATHMAP['pathmap_version'], 'orchestrator_root': PATHMAP['orchestrator_root'],
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'build_scope': build_scope, 'gate_files': gate_files, 'produced': produced,
        'approve_checks': approve_checks, 'task_checks': task_checks, 'check_extra': check_extra, 'require_review': True,
        'extra_commands': {'justify-omission': (_justify_parser, _justify), 'set-scope': (_scope_parser, _set_scope)},
        'legacy': 'architecture-state-json', 'legacy_formats': {'architecture-state-json': (_legacy_reader, _LEGACY_FILES)}}

if __name__ == '__main__':
    run_core.main(SPEC)
