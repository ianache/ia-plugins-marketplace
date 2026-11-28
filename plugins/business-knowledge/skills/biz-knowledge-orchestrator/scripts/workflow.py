#!/usr/bin/env python3
"""Control local y auditable del run de Business Knowledge (G0-G6). Solo biblioteca estándar."""
import argparse, datetime, json, pathlib, sys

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
def _pathmap():
    for d in pathlib.Path(__file__).resolve().parents:
        f = d / 'assets' / 'pathmap.json'
        if f.is_file(): return json.loads(f.read_text(encoding='utf-8'))
    raise SystemExit('assets/pathmap.json no encontrado')
OUT_DIR = {k: v.rstrip('/') for k, v in _pathmap()['document_types'].items()}  # fuente unica: assets/pathmap.json
ORCH_ROOT = _pathmap()['orchestrator_root'].strip('/')  # campo orchestrator_root de pathmap.json
# 'incremental' actualiza una línea base existente: omite el contexto y el mapa de actores/capacidades (G1, G2).
OMITTABLE = ['G5']  # D-24: un cambio que no toca el modelo de información puede omitir T05/G5 con justificación
SCENARIOS = {'greenfield': [], 'brownfield': [], 'evolution': [], 'incremental': ['G1', 'G2']}
STATES = {'PENDING', 'READY', 'IN_PROGRESS', 'BLOCKED', 'NEEDS_REVIEW', 'DONE', 'FAILED'}
TRANS = {'PENDING': {'READY', 'BLOCKED'}, 'READY': {'IN_PROGRESS', 'BLOCKED'},
         'IN_PROGRESS': {'NEEDS_REVIEW', 'FAILED', 'BLOCKED'}, 'NEEDS_REVIEW': {'DONE', 'FAILED', 'BLOCKED'},
         'FAILED': {'READY'}, 'BLOCKED': {'READY'}, 'DONE': set()}
GATE_STATUS = {'NOT_READY', 'PENDING_APPROVAL', 'APPROVED', 'OMITTED'}


# BEGIN okf-promote
# Bloque común (fuente: plugins/scripts/okf_promote_block.py; se copia con plugins/scripts/sync_promote.py; no editar a mano).
# Regla STD-OKF-001: un artefacto pasa a `status: stable` solo al aprobar el gate que lo cubre; vuelve a `draft` si el
# gate se reabre o si el archivo se edita después de la aprobación. Solo biblioteca estándar.
import hashlib as _okf_hl, re as _okf_re, pathlib as _okf_pl, datetime as _okf_dt
_OKF_FM = _okf_re.compile(rb'\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', _okf_re.S)
_OKF_STATUS_LINE = _okf_re.compile(r'^(status:[ \t]*)(["\']?)[A-Za-z_-]*\2([ \t]*(?:#.*?)?)(\r?)$')


def okf_meta(path):
    """(type, status) del frontmatter. (None, None) si no hay frontmatter; status '' si falta la clave."""
    try: b = _okf_pl.Path(path).read_bytes()
    except OSError: return None, None
    m = _OKF_FM.match(b)
    if not m: return None, None
    fm = m.group(1).decode('utf-8', 'replace')
    t = _okf_re.search(r'^type:[ \t]*["\']?([^\s"\'#]+)', fm, _okf_re.M)
    s = _okf_re.search(r'^status:[ \t]*["\']?([A-Za-z_-]+)', fm, _okf_re.M)
    return (t.group(1) if t else None), (s.group(1) if s else '')


def okf_set_status(path, value):
    """Cambia solo la clave `status` del frontmatter (la crea si falta). Devuelve False si no hay frontmatter."""
    p = _okf_pl.Path(path); b = p.read_bytes(); m = _OKF_FM.match(b)
    if not m: return False
    lines = m.group(1).decode('utf-8').split('\n'); done = False
    for i, l in enumerate(lines):
        mm = _OKF_STATUS_LINE.match(l)
        if mm:
            lines[i] = mm.group(1) + value + mm.group(3) + mm.group(4); done = True; break
    if not done:
        cr = '\r' if lines and lines[0].endswith('\r') else ''
        lines.append('status: ' + value + cr)
    p.write_bytes(b[:m.start(1)] + '\n'.join(lines).encode('utf-8') + b[m.end(1):])
    return True


def okf_sha(path): return _okf_hl.sha256(_okf_pl.Path(path).read_bytes()).hexdigest()


def okf_since(isos):
    """Época mínima (con 2 s de tolerancia del sistema de archivos) de una lista de instantes ISO 8601; None si no hay."""
    ts = [_okf_dt.datetime.fromisoformat(x).timestamp() for x in isos if x]
    return (min(ts) - 2) if ts else None


def okf_collect(targets, since=None, statuses=('', 'draft')):
    """Archivos candidatos. targets: [(ruta de archivo o carpeta, tipo OKF esperado)].
    Solo `.md` con frontmatter, `type` igual al esperado, `status` en `statuses` (None = cualquiera) y modificados desde `since`."""
    out, seen = [], set()
    for loc, typ in targets:
        loc = _okf_pl.Path(loc)
        files = [loc] if loc.is_file() else (sorted(loc.rglob('*.md')) if loc.is_dir() else [])
        for f in files:
            t, s = okf_meta(f)
            if t is None or (typ and t.casefold() != str(typ).casefold()) or (statuses is not None and s not in statuses): continue
            if since is not None and f.stat().st_mtime < since: continue
            if f not in seen: seen.add(f); out.append(f)
    return out


def _okf_rel(ws, f):
    f = _okf_pl.Path(f).resolve(); ws = _okf_pl.Path(ws).resolve()
    return f.relative_to(ws).as_posix() if f.is_relative_to(ws) else f.as_posix()


_OKF_COND_LINE = _okf_re.compile(r'^(x-condition:[ \t]*)(?!null[ \t]*(?:#.*)?\r?$)[^#\r\n]*?([ \t]*(?:#.*?)?)(\r?)$')


def okf_null_condition(path):
    """Al pasar a `stable`, `x-condition` (estado operativo, solo válido en draft) queda en null si existía."""
    p = _okf_pl.Path(path); b = p.read_bytes(); m = _OKF_FM.match(b)
    if not m: return False
    lines = m.group(1).decode('utf-8').split('\n'); chg = False
    for i, l in enumerate(lines):
        mm = _OKF_COND_LINE.match(l)
        if mm: lines[i] = 'x-condition: null' + (mm.group(2) if mm.group(2).strip() else '') + mm.group(3); chg = True; break
    if chg: p.write_bytes(b[:m.start(1)] + '\n'.join(lines).encode('utf-8') + b[m.end(1):])
    return chg


def okf_promote(ws, files):
    """Pone `status: stable`, deja `x-condition` en null y devuelve los registros [{path, sha256}] del contenido aprobado."""
    recs = []
    for f in files:
        if okf_set_status(f, 'stable'): okf_null_condition(f); recs.append({'path': _okf_rel(ws, f), 'sha256': okf_sha(f)})
    return recs


def _okf_abs(ws, r): p = _okf_pl.Path(r['path']); return p if p.is_absolute() else _okf_pl.Path(ws) / p


def okf_demote(ws, recs):
    """Vuelve a `draft` los archivos registrados que sigan en `stable`. Devuelve las rutas cambiadas."""
    ch = []
    for r in recs or []:
        f = _okf_abs(ws, r)
        if f.is_file() and okf_meta(f)[1] == 'stable' and okf_set_status(f, 'draft'): ch.append(r['path'])
    return ch


def okf_demote_overlap(ws, produced, items):
    """Al reabrir un gate: lo que sus tareas producen y otro gate (`items`, con clave `artifacts`) ya tenía registrado
    vuelve a draft y se retira de ese registro. Devuelve las rutas degradadas."""
    ps = {_okf_pl.Path(x).resolve() for x in produced}; ch = []
    for it in items:
        keep = []
        for r in it.get('artifacts') or []:
            if _okf_abs(ws, r).resolve() in ps: ch += okf_demote(ws, [r])
            else: keep.append(r)
        it['artifacts'] = keep
    return ch


def okf_drift(ws, recs):
    """Rutas registradas cuyo contenido cambió (o ya no existe) desde la aprobación."""
    return [r['path'] for r in recs or [] if not _okf_abs(ws, r).is_file() or okf_sha(_okf_abs(ws, r)) != r['sha256']]
# END okf-promote


def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def fail(s): raise ValueError(s)
def load(p): return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
def save(p, o): pathlib.Path(p).write_text(json.dumps(o, indent=2, ensure_ascii=False), encoding='utf-8')
def paths(r): return r / 'execution-plan.json', r / 'task-ledger.json', r / 'gate-register.json'


def included(omitted): return [g for g in GATES if g not in omitted]


def check(r):
    plan, ledger, gates = map(load, paths(r))
    tasks = plan['tasks']; ids = [t['id'] for t in tasks]
    if not ids or len(ids) != len(set(ids)): fail('IDs de tarea vacíos o duplicados')
    if plan.get('pathmap_version') != PATHMAP_VERSION: fail('versión de pathmap distinta de ' + PATHMAP_VERSION)
    omitted = plan.get('omitted_gates', [])
    if omitted and not plan.get('omission_justification'): fail('gates omitidos sin justificación')
    by = {t['id']: t for t in tasks}
    for t in tasks:
        if t['gate'] not in GATES or t['entry_gate'] not in GATES: fail('gate desconocido en ' + t['id'])
        if GATES.index(t['entry_gate']) >= GATES.index(t['gate']):
            fail('gate cycle: %s entra en %s pero cierra %s' % (t['id'], t['entry_gate'], t['gate']))
        for d in t['depends_on']:
            if d not in by: fail('dependencia inexistente ' + d)
            if GATES.index(by[d]['gate']) > GATES.index(t['entry_gate']): fail('gate cycle: %s depende de un gate posterior vía %s' % (t['id'], d))
        if not t['outputs'] or not t['output_paths']: fail('contrato incompleto en ' + t['id'])
    seen, stack = set(), set()
    def visit(x):
        if x in stack: fail('ciclo en ' + x)
        if x in seen: return
        stack.add(x)
        for d in by[x]['depends_on']: visit(d)
        stack.discard(x); seen.add(x)
    for x in by: visit(x)
    if {e['task_id'] for e in ledger['entries']} != set(ids): fail('el ledger no coincide con el plan')
    if any(e['status'] not in STATES for e in ledger['entries']): fail('estado de tarea inválido')
    gs = {g['id']: g for g in gates['gates']}
    if set(gs) != set(GATES): fail('gates incompletos')
    if any(g['status'] not in GATE_STATUS for g in gs.values()): fail('estado de gate inválido')
    if any(g['status'] == 'APPROVED' and not all(g.get(k) for k in ('approver', 'decided_at', 'evidence')) for g in gs.values()):
        fail('aprobación de gate sin sustento')
    _sweep(r, plan, ledger, gates)
    return plan, ledger, gates


def init(a):
    r = pathlib.Path(a.run); ws = pathlib.Path(a.workspace).resolve()
    if not r.resolve().is_relative_to(ws / ORCH_ROOT):
        fail('el run debe estar en ' + ORCH_ROOT)
    omitted = list(SCENARIOS[a.scenario]) + [g for g in (getattr(a, 'omit', None) or []) if g not in SCENARIOS[a.scenario]]
    if omitted and not a.justification: fail('el escenario ' + a.scenario + ' omite ' + ','.join(omitted) + ': use --justification')
    r.mkdir(parents=True, exist_ok=False)
    chosen = [t for t in TASKS if t[2] not in omitted]
    chosen_ids = [t[0] for t in chosen]
    inc = included(omitted); tasks = []; prev = None
    for tid, skill, gate, outs in chosen:
        if tid in DEPS:
            deps = [d for d in DEPS[tid] if d in chosen_ids] or ([prev] if prev else [])
        else:
            deps = [prev] if prev else []
        tasks.append({'id': tid, 'skill': skill, 'depends_on': deps, 'outputs': outs,
                      'output_paths': {o: OUT_DIR.get(o, ORCH_ROOT + '/' + r.name) for o in outs},
                      'entry_gate': inc[inc.index(gate) - 1], 'gate': gate, 'pathmap_version': PATHMAP_VERSION})
        prev = tid
    save(r / 'execution-plan.json', {'run_id': r.name, 'scenario': a.scenario, 'workspace_root': str(ws),
                                     'pathmap_version': PATHMAP_VERSION, 'omitted_gates': omitted,
                                     'omission_justification': a.justification, 'tasks': tasks})
    save(r / 'task-ledger.json', {'run_id': r.name, 'entries': [{'task_id': t['id'], 'skill': t['skill'], 'status': 'PENDING',
                                  'attempt': 0, 'updated_at': None, 'actor': None, 'evidence': [], 'reason': None} for t in tasks], 'history': []})
    save(r / 'gate-register.json', {'run_id': r.name, 'gates': [
        {'id': g, 'status': 'OMITTED' if g in omitted else ('PENDING_APPROVAL' if g == 'G0' else 'NOT_READY'),
         'approver': None, 'decided_at': None, 'evidence': []} for g in GATES]})
    check(r); print('inicializado', r)


def status(r):
    p, l, g = check(r)
    done = sum(e['status'] == 'DONE' for e in l['entries'])
    pend = [x['id'] for x in g['gates'] if x['status'] not in ('APPROVED', 'OMITTED')]
    return {'done': done, 'total': len(l['entries']), 'gates_pending': pend,
            'gates_at_risk': [x['id'] for x in g['gates'] if x.get('at_risk')],
            'tasks_at_risk': [e['task_id'] for e in l['entries'] if e.get('at_risk')]}


def check_evidence(ev, ws):
    """D-21: la evidencia debe ser un archivo existente dentro del workspace; se guarda su ruta relativa (portable)."""
    if not ev or not str(ev).strip(): fail('se requiere evidencia')
    root = pathlib.Path(ws).resolve(); f = pathlib.Path(ev)
    f = (f if f.is_absolute() else root / f).resolve()
    if not f.is_file(): fail('la evidencia debe ser un archivo existente: ' + str(ev))
    if not f.is_relative_to(root): fail('la evidencia debe estar dentro del workspace: ' + str(ev))
    return f.relative_to(root).as_posix()

def transition(a):
    r = pathlib.Path(a.run); p, l, g = check(r)
    task = next((t for t in p['tasks'] if t['id'] == a.task), None)
    if not task: fail('tarea desconocida')
    e = next(x for x in l['entries'] if x['task_id'] == a.task); old, new = e['status'], a.to
    if new not in TRANS[old]: fail('transición prohibida %s -> %s' % (old, new))
    if new in ('READY', 'IN_PROGRESS'):
        if any(next(x for x in l['entries'] if x['task_id'] == d)['status'] != 'DONE' for d in task['depends_on']): fail('dependencias sin DONE')
        if next(x for x in g['gates'] if x['id'] == task['entry_gate'])['status'] != 'APPROVED': fail('gate de entrada sin aprobar: ' + task['entry_gate'])
    ev = check_evidence(a.evidence, p['workspace_root']) if (a.evidence or new in ('NEEDS_REVIEW', 'DONE')) else None
    if new == 'DONE' and old != 'NEEDS_REVIEW': fail('debe pasar por revisión')
    if new == 'IN_PROGRESS': e['attempt'] += 1
    if new in ('IN_PROGRESS', 'DONE'): e.pop('at_risk', None)
    e.update(status=new, updated_at=now(), actor=a.actor, reason=a.reason)
    if ev: e['evidence'].append(ev)
    l['history'].append({'task_id': a.task, 'from': old, 'to': new, 'at': e['updated_at'], 'actor': a.actor, 'reason': a.reason})
    save(paths(r)[1], l); print(a.task, old, '->', new)


def approve(a):
    r = pathlib.Path(a.run); p, l, g = check(r)
    item = next((x for x in g['gates'] if x['id'] == a.gate), None)
    if not item: fail('gate desconocido')
    if item['status'] in ('APPROVED', 'OMITTED'): fail('el gate ya está resuelto: ' + item['status'])
    if not a.actor.startswith('human:'): fail('el aprobador debe ser human:<nombre>')
    ev = check_evidence(a.evidence, p['workspace_root'])
    inc = included(p.get('omitted_gates', [])); prev = inc[inc.index(a.gate) - 1] if a.gate != 'G0' else None
    if prev and next(x for x in g['gates'] if x['id'] == prev)['status'] != 'APPROVED': fail('gate previo sin aprobar: ' + prev)
    for t in p['tasks']:
        if t['gate'] == a.gate and next(e for e in l['entries'] if e['task_id'] == t['id'])['status'] != 'DONE':
            fail('tarea %s sin DONE' % t['id'])
    ws, fl = _gate_files(p, l, a.gate)
    item.update(status='APPROVED', approver=a.actor, decided_at=now(), evidence=[ev], artifacts=okf_promote(ws, fl))
    item.pop('at_risk', None)
    save(paths(r)[2], g); print(a.gate, 'APPROVED (declaración registrada; la identidad no se autentica); artefactos stable: %d' % len(item['artifacts']))


def _gate_files(p, l, gate):
    """Archivos OKF que el gate cubre: tipo esperado, draft y creados o modificados por las tareas que lo producen.
    Un tipo que un gate posterior vuelve a producir se promueve solo en ese último gate (evita reabrir por una ampliación legítima)."""
    ws = pathlib.Path(p['workspace_root']); tg = [t for t in p['tasks'] if t['gate'] == gate]
    later = {o for t in p['tasks'] if GATES.index(t['gate']) > GATES.index(gate) for o in t['outputs']}
    types = {o for t in tg for o in t['outputs']} - later
    prod = {t['id'] for t in p['tasks'] if set(t['outputs']) & types}
    since = okf_since([h['at'] for h in l['history'] if h['task_id'] in prod and h['to'] == 'IN_PROGRESS'])
    return ws, okf_collect([(ws / t['output_paths'][o], o) for t in tg for o in t['outputs'] if o in types], since)


def _produced(p, gate):
    """Todo lo que producen las tareas del gate, en cualquier estado (para degradar lo que otro gate ya promovió)."""
    ws = pathlib.Path(p['workspace_root'])
    return okf_collect([(ws / t['output_paths'][o], o) for t in p['tasks'] if t['gate'] == gate for o in t['outputs']], None, None)


def _reopen(p, g, gate, actor, reason):
    """Anula la aprobación del gate: sus artefactos vuelven a draft y los gates posteriores aprobados quedan en riesgo."""
    ws = pathlib.Path(p['workspace_root']); item = next(x for x in g['gates'] if x['id'] == gate)
    prev = {k: item.get(k) for k in ('approver', 'decided_at', 'evidence')}
    inc = included(p.get('omitted_gates', []))
    demoted = okf_demote(ws, item.get('artifacts')) + okf_demote_overlap(ws, _produced(p, gate), [x for x in g['gates'] if x['id'] in inc and inc.index(x['id']) > inc.index(gate) and x['status'] == 'APPROVED'])
    item.update(status='PENDING_APPROVAL', approver=None, decided_at=None, evidence=[], artifacts=[])
    item.pop('at_risk', None)
    item['reopened'] = {'by': actor, 'at': now(), 'reason': reason, 'demoted': demoted, 'previous': prev}
    inc = included(p.get('omitted_gates', []))
    for x in g['gates']:
        if x['id'] in inc and inc.index(x['id']) > inc.index(gate) and x['status'] == 'APPROVED':
            x['at_risk'] = {'since': now(), 'because': gate, 'reason': reason}
    return demoted


def _sweep(r, p, l, g):
    """Un artefacto aprobado que se editó después de la aprobación invalida el gate que lo aprobó."""
    ws = pathlib.Path(p['workspace_root']); chg = False
    for item in g['gates']:
        if item['status'] == 'APPROVED' and item.get('artifacts'):
            d = okf_drift(ws, item['artifacts'])
            if d:
                _reopen(p, g, item['id'], 'process:okf-drift', 'edición posterior a la aprobación: ' + ', '.join(d)); chg = True
                print('AVISO: %s reabierto por edición posterior a la aprobación: %s' % (item['id'], ', '.join(d)), file=sys.stderr)
    if chg: save(paths(r)[2], g)


def _human(actor):
    if not actor.startswith('human:'): fail('la decisión debe ser human:<nombre>')


def reopen_gate(a):
    r = pathlib.Path(a.run); p, l, g = check(r); _human(a.actor)
    item = next((x for x in g['gates'] if x['id'] == a.gate), None)
    if not item: fail('gate desconocido')
    if item['status'] != 'APPROVED': fail('solo se reabre un gate APPROVED: ' + item['status'])
    d = _reopen(p, g, a.gate, a.actor, a.reason); save(paths(r)[2], g)
    print(a.gate, 'reabierto (PENDING_APPROVAL); artefactos devueltos a draft: %d' % len(d))


def reopen_task(a):
    r = pathlib.Path(a.run); p, l, g = check(r); _human(a.actor)
    task = next((t for t in p['tasks'] if t['id'] == a.task), None)
    if not task: fail('tarea desconocida')
    e = next(x for x in l['entries'] if x['task_id'] == a.task)
    if e['status'] != 'DONE': fail('solo se reabre una tarea DONE: ' + e['status'])
    gi = lambda x: next(y for y in g['gates'] if y['id'] == x)
    new = 'READY' if gi(task['entry_gate'])['status'] == 'APPROVED' else 'PENDING'
    e.update(status=new, updated_at=now(), actor=a.actor, reason=a.reason)
    l['history'].append({'task_id': a.task, 'from': 'DONE', 'to': new, 'at': e['updated_at'], 'actor': a.actor, 'reason': a.reason})
    dep, todo = set(), [a.task]
    while todo:
        x = todo.pop()
        for t in p['tasks']:
            if x in t['depends_on'] and t['id'] not in dep: dep.add(t['id']); todo.append(t['id'])
    for en in l['entries']:
        if en['task_id'] in dep and en['status'] == 'DONE': en['at_risk'] = {'since': e['updated_at'], 'because': a.task, 'reason': a.reason}
    if gi(task['gate'])['status'] == 'APPROVED':
        _reopen(p, g, task['gate'], a.actor, 'tarea %s reabierta: %s' % (a.task, a.reason)); save(paths(r)[2], g)
    save(paths(r)[1], l); print(a.task, 'DONE ->', new, '| dependientes en riesgo:', sorted(dep) or '-')


def accept_risk(a):
    r = pathlib.Path(a.run); p, l, g = check(r); _human(a.actor)
    item = next((x for x in g['gates'] if x['id'] == a.gate), None)
    if not item or not item.get('at_risk'): fail('el gate no está en riesgo')
    item['risk_accepted'] = {'by': a.actor, 'at': now(), 'reason': a.reason, 'because': item['at_risk']['because']}; item.pop('at_risk')
    save(paths(r)[2], g); print(a.gate, 'riesgo aceptado')


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('init'); s.add_argument('run'); s.add_argument('--scenario', required=True, choices=sorted(SCENARIOS))
    s.add_argument('--workspace', default='.'); s.add_argument('--justification')
    s.add_argument('--omit', action='append', default=[], choices=OMITTABLE, help='omite el gate G5 y sus tareas T05 (IMD) y T07 (BSN) (requiere --justification); hoy solo G5 cuando el cambio no toca el modelo de información ni requiere escenarios de negocio')
    sub.add_parser('check').add_argument('run'); sub.add_parser('status').add_argument('run')
    s = sub.add_parser('transition'); s.add_argument('run'); s.add_argument('--task', required=True)
    s.add_argument('--to', required=True, choices=sorted(STATES)); s.add_argument('--actor', required=True)
    s.add_argument('--reason', required=True); s.add_argument('--evidence')
    s = sub.add_parser('approve-gate'); s.add_argument('run'); s.add_argument('--gate', required=True)
    s.add_argument('--actor', required=True); s.add_argument('--evidence', required=True)
    for nm, extra in (('reopen-gate', '--gate'), ('reopen-task', '--task'), ('accept-risk', '--gate')):
        s = sub.add_parser(nm); s.add_argument('run'); s.add_argument(extra, required=True)
        s.add_argument('--actor', required=True); s.add_argument('--reason', required=True)
    a = ap.parse_args()
    try:
        if a.cmd == 'init': init(a)
        elif a.cmd == 'check': check(pathlib.Path(a.run)); print('DAG, ledger y gates válidos estructuralmente')
        elif a.cmd == 'status': print(json.dumps(status(pathlib.Path(a.run))))
        elif a.cmd == 'transition': transition(a)
        elif a.cmd == 'approve-gate': approve(a)
        elif a.cmd == 'reopen-gate': reopen_gate(a)
        elif a.cmd == 'reopen-task': reopen_task(a)
        else: accept_risk(a)
    except (ValueError, KeyError, FileNotFoundError, json.JSONDecodeError) as ex:
        print('ERROR:', ex, file=sys.stderr); sys.exit(2)


if __name__ == '__main__':
    main()
