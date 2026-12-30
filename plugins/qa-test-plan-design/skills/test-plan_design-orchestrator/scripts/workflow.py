#!/usr/bin/env python3
"""Orquestador test-plan_design (T01-T04) sobre iap_kbm_core (STD-RUN-001).

Planea y diseña pruebas sobre un DSP aprobado (status: stable). Los entregables van bajo
testing/<DSP-ID>/<SSP-ID>/ (SSP-000 si no hay SSP); el estado del run va bajo .iap_kbm/qa-test-plan-design/runs/<run-id>/.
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
DSP_RE = re.compile(r'^DSP-\d{3}$')
SSP_RE = re.compile(r'^SSP-\d{3}$')
SSP_DEFAULT = 'SSP-000'  # sin SSP: los entregables van a testing/<DSP>/SSP-000/, así no colisionan al crear SSP después
SCENARIOS = ['greenfield', 'brownfield', 'evolution', 'regression']
# (tarea, skill, gate de salida, tipos producidos)
TASKS = [
    ('T01', 'qa-feature-analyzer', 'G1', ['QFA']),
    ('T02', 'qa-test-design', 'G2', ['QTS', 'TSN', 'TC']),
    ('T03', 'qa-test-data-designer', 'G3', ['TDR', 'TEST_DATA_POOL']),
    ('T04', 'qa-test-design-reviewer', 'G4', ['QTR']),
]
GATES = ['G0', 'G1', 'G2', 'G3', 'G4']


def _find(rel):
    for d in _HERE.parents:
        f = d / rel
        if f.is_file():
            return json.loads(f.read_text(encoding='utf-8'))
    raise SystemExit(rel + ' no encontrado')


_PM = _find('assets/pathmap.json')
PLUGIN_VERSION = _find('.claude-plugin/plugin.json')['version']
ORCH_ROOT = _PM['artifact_routing']['run_control'].rstrip('/').replace('<run-id>', '')


def _dsp(value):
    if not DSP_RE.match(value or ''):
        raise SystemExit('DSP-ID inválido %r: formato DSP-NNN' % value)
    return value


def _stable(path, etiqueta='el DSP'):
    """Frontmatter de un Markdown: status debe ser 'stable'. Sale con error si no lo es."""
    p = pathlib.Path(path)
    if not p.is_file():
        raise SystemExit('no existe el documento de %s: %s' % (etiqueta, path))
    raw = p.read_text(encoding='utf-8', errors='replace')
    front = {}
    if raw.startswith('---'):
        import yaml
        front = yaml.safe_load(raw.split('---', 2)[1]) or {}
    status = front.get('status')
    if status != 'stable':
        raise SystemExit('%s debe estar en status: stable para planificar (está en %r): %s' % (etiqueta, status, path))


def _ssp(value):
    if not SSP_RE.match(value or ''):
        raise SystemExit('SSP-ID inválido %r: formato SSP-NNN' % value)
    return value


def _outputs(dsp, ssp, types):
    out = []
    for t in types:
        rel = _PM['document_types'][t].replace('<dsp>', dsp).replace('<ssp>', ssp)
        out.append({'type': t, 'path': rel})
    return out


def init_args(p):
    p.add_argument('--dsp-id', required=True, help='DSP-NNN del plan')
    p.add_argument('--dsp-path', required=True, help='Documento del DSP (debe estar en status: stable)')
    p.add_argument('--ssp-id', default=SSP_DEFAULT, help='SSP-NNN del sprint; sin valor se usa SSP-000')
    p.add_argument('--ssp-path', default=None, help='Documento del SSP (obligatorio con --ssp-id distinto de SSP-000; debe estar en status: stable)')
    p.add_argument('--scenario', required=True, choices=SCENARIOS)


def build_plan(a):
    dsp, ssp = _dsp(a.dsp_id), _ssp(a.ssp_id)
    tasks, prev = [], None
    for tid, skill, gate, types in TASKS:
        requires = ['G0'] if tid == 'T01' else [GATES[GATES.index(gate) - 1]]
        tasks.append({'id': tid, 'skill': skill, 'gate': gate,
                      'depends_on': [prev] if prev else [],
                      'requires_gates': requires, 'outputs': _outputs(dsp, ssp, types)})
        prev = tid
    gates = []
    for i, g in enumerate(GATES):
        gates.append({'id': g, 'title': g,
                      'after': [t['id'] for t in tasks if t['gate'] == g],
                      'requires': [GATES[i - 1]] if i else [],
                      'proposal': 'optional'})
    return {'tasks': tasks, 'gates': gates}


def init_meta(a):
    _stable(a.dsp_path)
    dsp, ssp = _dsp(a.dsp_id), _ssp(a.ssp_id)
    return {'dsp': dsp, 'ssp': ssp, 'dsp_path': a.dsp_path, 'scenario': a.scenario,
            'deliverable_root': 'testing/%s/%s/' % (dsp, ssp)}


def check_extra(r):
    """Invariante de ubicación: toda salida cuelga de testing/<DSP-ID>/<SSP-ID>/ y no escapa del workspace."""
    meta = (r.run or {}).get('meta') or {}
    if not meta.get('dsp') or not meta.get('ssp'):
        return ['run sin DSP o SSP registrado en run.yaml']
    prefix = 'testing/%s/%s/' % (meta['dsp'], meta['ssp'])
    errors = []
    for t in r.plan['tasks']:
        for o in t.get('outputs', []):
            p = o['path']
            if not p.startswith(prefix) or '..' in pathlib.PurePosixPath(p).parts:
                errors.append('%s: salida fuera de %s: %s' % (t['id'], prefix, p))
    if r.run.get('pathmap_version') != PATHMAP_VERSION:
        errors.append('pathmap version distinta de ' + PATHMAP_VERSION)
    from iap_kbm_core.validators import validate_okf_file
    for t in r.plan['tasks']:
        for o in t.get('outputs', []):
            f = pathlib.Path(r.ws) / o['path']
            if f.is_file() and f.suffix == '.md':
                errors += ['%s %s: %s' % (t['id'], o['path'], e) for e in validate_okf_file(str(f), strict_kb=True)]
    return errors


SPEC = {
    'plugin': 'qa-test-plan-design',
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

def _precheck_init(argv):
    """Valida el DSP antes de que el core cree el run: run_core crea la carpeta antes de init_meta,
    así que un DSP rechazado dejaría un run huérfano. Lee --dsp-id y --dsp-path de la línea de comandos."""
    def valor(nombre):
        return argv[argv.index(nombre) + 1] if nombre in argv and argv.index(nombre) + 1 < len(argv) else None
    _dsp(valor('--dsp-id'))
    _stable(valor('--dsp-path'))
    ssp = _ssp(valor('--ssp-id') or SSP_DEFAULT)
    if ssp != SSP_DEFAULT:
        _stable(valor('--ssp-path') or '', 'el SSP')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        _precheck_init(sys.argv[2:])
    run_core.main(SPEC)
