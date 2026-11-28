#!/usr/bin/env python3
"""Núcleo común de los orquestadores (STD-RUN-001). Requiere PyYAML.

Fuente: plugins/scripts/run_core.py. Se copia a cada plugin con plugins/scripts/sync_core.py; no editar las copias.
Cada plugin declara un `spec` (grafo y particularidades) y llama a `run_core.main(spec)`.
"""
import argparse, datetime as _rc_dt, hashlib as _rc_hl, json as _rc_json, os as _rc_os, shutil as _rc_sh, sys, tempfile as _rc_tmp, uuid as _rc_uuid
import yaml as _rc_yaml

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


SCHEMA = '1.0.0'
TASK_STATES = ('PENDING', 'IN_PROGRESS', 'IN_REVIEW', 'DONE', 'BLOCKED', 'FAILED', 'SKIPPED')
START_FROM = ('PENDING', 'BLOCKED', 'FAILED')
RESULT_STATES = ('IN_REVIEW', 'BLOCKED', 'FAILED')
PROPOSAL_RESULTS = ('READY', 'NOT_READY', 'UNCERTAIN', 'BLOCKED')
ID_RE = _okf_re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$')


def now(): return _rc_dt.datetime.now().astimezone().isoformat(timespec='seconds')
def fail(msg): sys.exit('ERROR: ' + msg)
def _sha(p): return _rc_hl.sha256(_okf_pl.Path(p).read_bytes()).hexdigest()


def _load(p):
    p = _okf_pl.Path(p)
    if not p.is_file(): fail('falta ' + p.name)
    return _rc_yaml.safe_load(p.read_text(encoding='utf-8')) or {}


def _save(p, obj):
    p = _okf_pl.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = _rc_tmp.mkstemp(dir=p.parent, prefix='.rc-')
    try:
        with _rc_os.fdopen(fd, 'w', encoding='utf-8') as f: _rc_yaml.safe_dump(obj, f, sort_keys=False, allow_unicode=True)
        _rc_os.replace(tmp, p)
    finally:
        if _rc_os.path.exists(tmp): _rc_os.unlink(tmp)


def _rel(base, p):
    p = _okf_pl.Path(p).resolve()
    return p.relative_to(_okf_pl.Path(base).resolve()).as_posix() if p.is_relative_to(_okf_pl.Path(base).resolve()) else p.as_posix()


def _human(actor):
    if not str(actor or '').startswith('human:') or len(str(actor)) <= len('human:'): fail('el actor debe ser human:<id>')


class Run:
    """Run abierto: archivos YAML cargados y operaciones comunes. `spec` lo declara cada plugin."""

    def __init__(self, ws, run_id, spec):
        if not ID_RE.match(run_id or ''): fail('run-id inválido (letras, números, punto, guion, guion bajo; 1–100)')
        self.ws = _okf_pl.Path(ws).resolve(); self.id = run_id; self.spec = spec
        self.dir = self.ws / spec['orchestrator_root'].strip('/') / run_id

    def f(self, name): return self.dir / name

    def open(self):
        if not self.f('run.yaml').is_file(): fail('no existe el run ' + self.id)
        self.run, self.plan, self.ledger, self.gates = (_load(self.f(n)) for n in ('run.yaml', 'plan.yaml', 'ledger.yaml', 'gates.yaml'))
        self.sweep(); return self

    def save(self, *names):
        for n in names or ('ledger', 'gates'): _save(self.f(n + '.yaml'), getattr(self, n))

    def event(self, **kw):
        with self.f('events.jsonl').open('a', encoding='utf-8') as fh: fh.write(_rc_json.dumps(dict(kw, at=now()), ensure_ascii=False) + '\n')

    def task(self, tid):
        t = next((x for x in self.plan['tasks'] if x['id'] == tid), None)
        if t is None: fail('tarea desconocida: ' + str(tid))
        return t

    def gate(self, gid):
        g = next((x for x in self.plan['gates'] if x['id'] == gid), None)
        if g is None: fail('gate desconocido: ' + str(gid))
        return g

    def tstat(self, tid): return self.ledger['tasks'][tid]['status']
    def gstat(self, gid): return self.gates[gid]['status']
    def gate_ok(self, gid): return self.gstat(gid) in ('APPROVED', 'OMITTED')

    def blockers(self, t):
        return [d for d in t.get('depends_on', []) if self.tstat(d) not in ('DONE', 'SKIPPED')] + \
               [g for g in t.get('requires_gates', []) if not self.gate_ok(g)]

    def ready(self): return [t['id'] for t in self.plan['tasks'] if self.tstat(t['id']) == 'PENDING' and not self.blockers(t)]

    def move(self, tid, to, actor='process:run-core', reason=None, **extra):
        e = self.ledger['tasks'][tid]; old = e['status']
        self.ledger['history'].append({'task': tid, 'from': old, 'to': to, 'at': now(), 'actor': actor, 'reason': reason})
        e.update(status=to, updated_at=now(), **extra); self.event(task=tid, to=to)

    # ---- promoción a stable y reapertura (STD-OKF-001 v0.4.0) ----
    def gate_files(self, gid):
        hook = self.spec.get('gate_files')
        if hook: return hook(self, gid)
        g = self.gate(gid); order = [x['id'] for x in self.plan['gates']]; later = {o['type'] for x in self.plan['tasks'] if order.index(x['gate']) > order.index(gid) for o in x.get('outputs', [])}
        ts = [t for t in self.plan['tasks'] if t['gate'] == gid]
        outs = [(self.ws / o['path'], o['type']) for t in ts for o in t.get('outputs', []) if o['type'] not in later]
        started = [h['at'] for h in self.ledger['history'] if h['to'] == 'IN_PROGRESS' and h['task'] in {t['id'] for t in ts}]
        return okf_collect(outs, okf_since(started))

    def produced(self, gid):
        return okf_collect([(self.ws / o['path'], o['type']) for t in self.plan['tasks'] if t['gate'] == gid for o in t.get('outputs', [])], None, None)

    def _downstream(self, gid):
        gs, ts = {gid}, set()
        while True:
            nt = {t['id'] for t in self.plan['tasks'] if (set(t.get('requires_gates', [])) & gs) or (set(t.get('depends_on', [])) & ts)} - ts
            ng = {g['id'] for g in self.plan['gates'] if (set(g.get('requires', [])) & gs) or (set(g.get('after', [])) & (ts | nt))} - gs
            if not nt and not ng: return gs - {gid}, ts
            gs |= ng; ts |= nt

    def reopen_gate(self, gid, actor, reason):
        x = self.gates[gid]; demoted = okf_demote(self.ws, x.get('artifacts'))
        others = [y for k, y in self.gates.items() if k != gid and y.get('status') == 'APPROVED']
        demoted += okf_demote_overlap(self.ws, self.produced(gid), others)
        prev = {k: x.get(k) for k in ('proposal', 'decision')}
        self.gates[gid] = {'status': 'REOPENED', 'proposal': None, 'decision': None, 'artifacts': [], 'at_risk': None, 'risk_accepted': None,
                           'reopened': {'by': actor, 'at': now(), 'reason': reason, 'demoted': demoted, 'previous': prev}}
        dg, dt = self._downstream(gid); risk = {'since': now(), 'because': gid, 'reason': reason}
        for k in dg:
            if self.gates[k]['status'] == 'APPROVED': self.gates[k]['at_risk'] = risk
        for k in dt:
            if self.tstat(k) == 'DONE': self.ledger['tasks'][k]['at_risk'] = risk
        self.event(gate=gid, reopened_by=actor); return demoted

    def sweep(self):
        chg = False
        for gid, x in list(self.gates.items()):
            if x.get('status') == 'APPROVED' and x.get('artifacts'):
                d = okf_drift(self.ws, x['artifacts'])
                if d:
                    self.reopen_gate(gid, 'process:okf-drift', 'edición posterior a la aprobación: ' + ', '.join(d)); chg = True
                    print('AVISO: %s reabierto por edición posterior a la aprobación: %s' % (gid, ', '.join(d)), file=sys.stderr)
        if chg: self.save()

    def problems(self):
        out = []
        for gid, x in self.gates.items():
            g = self.gate(gid)
            if x['status'] == 'APPROVED':
                out += ['%s aprobado con %s sin aprobar' % (gid, r) for r in g.get('requires', []) if not self.gate_ok(r)]
                out += ['%s aprobado con la tarea %s sin DONE' % (gid, t) for t in g.get('after', []) if self.tstat(t) != 'DONE']
                if not (x.get('decision') or {}).get('actor', '').startswith('human:'): out.append('%s aprobado sin actor human:' % gid)
        for tid, e in self.ledger['tasks'].items():
            if e['status'] == 'DONE':
                if not e.get('evidence'): out.append('%s DONE sin evidencia' % tid)
                for ev in e.get('evidence') or []:
                    p = self.dir / ev['path']
                    if not p.is_file() or _sha(p) != ev['sha256']: out.append('%s: evidencia alterada o ausente: %s' % (tid, ev['path']))
        return out


# ------------------------------ comandos ------------------------------
def _check_plan(plan):
    ids = [t['id'] for t in plan['tasks']]; gids = [g['id'] for g in plan['gates']]
    if len(ids) != len(set(ids)) or len(gids) != len(set(gids)): fail('ids duplicados en el plan')
    for t in plan['tasks']:
        if t['gate'] not in gids or any(d not in ids or d == t['id'] for d in t.get('depends_on', [])) or any(g not in gids for g in t.get('requires_gates', [])): fail('dependencia inválida en ' + t['id'])
    for g in plan['gates']:
        if any(t not in ids for t in g.get('after', [])) or any(r not in gids for r in g.get('requires', [])): fail('referencia inválida en ' + g['id'])
    seen, stack = set(), set()
    deps = {t['id']: t.get('depends_on', []) for t in plan['tasks']}
    def visit(k):
        if k in stack: fail('ciclo de dependencias')
        if k in seen: return
        stack.add(k); [visit(d) for d in deps[k]]; stack.discard(k); seen.add(k)
    [visit(k) for k in ids]


def cmd_init(spec, a):
    r = Run(a.workspace, a.run_id, spec)
    if r.dir.exists(): fail('el run ya existe: ' + a.run_id)
    plan = spec['build_plan'](a); plan = dict({'schema_version': SCHEMA, 'run_id': a.run_id, 'revision': 0}, **plan); _check_plan(plan)
    for g in plan['gates']:
        g.setdefault('requires', []); g.setdefault('after', []); g.setdefault('proposal', 'optional')
        if g.get('omitted') and not str((g['omitted'] or {}).get('justification', '')).strip(): fail('el gate %s se omite sin justificación' % g['id'])
    r.dir.mkdir(parents=True)
    _save(r.f('plan.yaml'), plan)
    _save(r.f('ledger.yaml'), {'schema_version': SCHEMA, 'tasks': {t['id']: {'status': 'PENDING', 'execution_id': None, 'evidence': [], 'at_risk': None, 'updated_at': now()} for t in plan['tasks']}, 'history': []})
    _save(r.f('gates.yaml'), {g['id']: ({'status': 'OMITTED', 'omitted': g['omitted'], 'artifacts': []} if g.get('omitted') else {'status': 'PENDING', 'proposal': None, 'decision': None, 'artifacts': [], 'at_risk': None}) for g in plan['gates']})
    meta = spec['init_meta'](a) if spec.get('init_meta') else {}
    _save(r.f('run.yaml'), {'schema_version': SCHEMA, 'run_id': a.run_id, 'plugin': spec['plugin'], 'plugin_version': spec.get('plugin_version'), 'pathmap_version': spec.get('pathmap_version'),
                            'workspace_root': str(r.ws), 'created_at': now(), 'status': 'IN_PROGRESS', 'meta': meta})
    if spec.get('build_scope'): _save(r.f('scope.yaml'), spec['build_scope'](a))
    for t in plan['tasks']: (r.dir / 'tasks' / t['id'] / 'evidence').mkdir(parents=True)
    for g in plan['gates']: (r.dir / 'gates' / g['id'] / 'evidence').mkdir(parents=True)
    r.event(run=a.run_id, init=True); print('Run %s creado en %s' % (a.run_id, r.dir))


def cmd_status(r, a):
    print(_rc_yaml.safe_dump({'run': r.id, 'ready': r.ready(), 'tasks': {k: dict(status=v['status'], **({'at_risk': v['at_risk']['because']} if v.get('at_risk') else {})) for k, v in r.ledger['tasks'].items()},
                              'gates': {k: dict(status=v['status'], **({'at_risk': v['at_risk']['because']} if v.get('at_risk') else {})) for k, v in r.gates.items()}}, sort_keys=False, allow_unicode=True))


def cmd_check(r, a):
    p = r.problems(); print(_rc_yaml.safe_dump({'problems': p, 'gates_at_risk': [k for k, v in r.gates.items() if v.get('at_risk')], 'tasks_at_risk': [k for k, v in r.ledger['tasks'].items() if v.get('at_risk')]}, allow_unicode=True))
    if p: sys.exit(1)


def cmd_start(r, a):
    t = r.task(a.task)
    if r.tstat(a.task) not in START_FROM: fail('la tarea está %s' % r.tstat(a.task))
    b = r.blockers(t)
    if b: fail('bloqueada por: ' + ', '.join(b))
    r.move(a.task, 'IN_PROGRESS', execution_id=_rc_uuid.uuid4().hex, at_risk=None); r.save(); print(a.task, '-> IN_PROGRESS')


def _stash(r, tid, files):
    out = []; d = r.dir / 'tasks' / tid / 'evidence'
    for src in files:
        s = _okf_pl.Path(src).resolve()
        if not s.is_file(): fail('evidencia inexistente: ' + str(src))
        if not s.is_relative_to(r.ws): fail('la evidencia debe estar dentro del workspace: ' + str(src))
        dst = d / s.name; n = 1
        while dst.exists() and _sha(dst) != _sha(s): n += 1; dst = d / ('%s-%d%s' % (s.stem, n, s.suffix))
        if not dst.exists(): _rc_sh.copyfile(s, dst)
        out.append({'path': _rel(r.dir, dst), 'sha256': _sha(dst), 'source': _rel(r.ws, s)})
    return out


def cmd_complete(r, a):
    r.task(a.task)
    if r.tstat(a.task) not in ('IN_PROGRESS', 'IN_REVIEW'): fail('la tarea está %s' % r.tstat(a.task))
    if not a.evidence: fail('complete exige al menos una evidencia')
    ev = _stash(r, a.task, a.evidence); r.move(a.task, 'DONE', evidence=ev, at_risk=None); r.save(); print(a.task, '-> DONE;', len(ev), 'evidencia(s)')


def cmd_update(r, a):
    r.task(a.task)
    if a.to not in ('BLOCKED', 'FAILED', 'SKIPPED'): fail('use BLOCKED, FAILED o SKIPPED')
    if not str(a.reason or '').strip(): fail('el motivo es obligatorio')
    if r.tstat(a.task) in ('DONE', 'SKIPPED'): fail('la tarea está %s' % r.tstat(a.task))
    r.move(a.task, a.to, reason=a.reason); r.save(); print(a.task, '->', a.to)


def cmd_submit_result(r, a):
    res = _load(a.result)
    for k in ('task_id', 'execution_id', 'status'):
        if not res.get(k): fail('el resultado no declara ' + k)
    tid = res['task_id']; r.task(tid)
    if res['status'] not in RESULT_STATES: fail('un especialista solo informa ' + '/'.join(RESULT_STATES))
    if r.tstat(tid) != 'IN_PROGRESS' or res['execution_id'] != r.ledger['tasks'][tid]['execution_id']: fail('resultado de una ejecución que no está vigente')
    if res['status'] == 'IN_REVIEW':
        arts = res.get('artifacts') or []
        if not arts: fail('IN_REVIEW exige artifacts')
        for x in arts:
            p = r.ws / x['path']
            if not p.is_file() or _sha(p) != x.get('sha256'): fail('artefacto ausente o con hash distinto: ' + x['path'])
    _save(r.dir / 'tasks' / tid / 'result.yaml', dict(res, recorded_at=now()))
    r.move(tid, res['status'], reason=res.get('blocked_reason') or '; '.join(map(str, res.get('errors') or [])) or None); r.save(); print(tid, '->', res['status'])


def cmd_propose(r, a):
    g = r.gate(a.gate)
    if r.gstat(a.gate) in ('APPROVED', 'OMITTED'): fail('el gate está %s' % r.gstat(a.gate))
    if a.result not in PROPOSAL_RESULTS: fail('resultado inválido: ' + '/'.join(PROPOSAL_RESULTS))
    refs = [e.strip() for e in a.evidence if e.strip()]
    if a.result == 'READY' and (not refs or not a.check): fail('READY exige al menos un check y una evidencia')
    prop = {'result': a.result, 'checks': a.check, 'evidence_refs': refs, 'recorded_at': now()}
    _save(r.dir / 'gates' / a.gate / 'proposal.yaml', prop); r.gates[a.gate].update(status='PROPOSED', proposal=prop, decision=None); r.save()
    r.event(gate=a.gate, proposed=a.result); print('Propuesta %s registrada para %s; requiere decisión humana.' % (a.result, a.gate))


def cmd_approve(r, a):
    g = r.gate(a.gate); x = r.gates[a.gate]
    if x['status'] in ('APPROVED', 'OMITTED'): fail('el gate ya está %s' % x['status'])
    _human(a.actor)
    if not str(a.evidence or '').strip(): fail('la referencia de decisión no puede estar vacía')
    pend = [q for q in g.get('requires', []) if not r.gate_ok(q)]
    if pend: fail('gates previos sin aprobar: ' + ', '.join(pend))
    pend = [t for t in g.get('after', []) if r.tstat(t) != 'DONE']
    if pend: fail('tareas sin DONE: ' + ', '.join(pend))
    if g.get('proposal') == 'required' and not (x.get('proposal') and x['proposal']['result'] == 'READY'): fail('el gate exige una propuesta READY')
    if x.get('proposal') and x['proposal']['result'] != 'READY': fail('la propuesta vigente no es READY')
    if r.spec.get('approve_checks'): r.spec['approve_checks'](r, a.gate)
    ev = a.evidence; p = _okf_pl.Path(a.evidence)
    if p.is_file() and p.resolve().is_relative_to(r.ws): ev = _stash_gate(r, a.gate, p)
    files = r.gate_files(a.gate); recs = okf_promote(r.ws, files)
    x.update(status='APPROVED', decision={'actor': a.actor, 'evidence': ev, 'at': now(), 'actor_authenticated_by_script': False}, artifacts=recs, at_risk=None)
    _save(r.dir / 'gates' / a.gate / 'decision.yaml', x['decision']); r.save(); r.event(gate=a.gate, approved_by=a.actor)
    print('%s APPROVED (declaración registrada; la identidad no se autentica); documentos stable: %d' % (a.gate, len(recs)))


def _stash_gate(r, gid, src):
    d = r.dir / 'gates' / gid / 'evidence'; dst = d / src.name
    if not dst.exists(): _rc_sh.copyfile(src, dst)
    return {'path': _rel(r.dir, dst), 'sha256': _sha(dst)}


def cmd_reopen_gate(r, a):
    _human(a.actor)
    if not str(a.reason or '').strip(): fail('el motivo es obligatorio')
    r.gate(a.gate)
    if r.gstat(a.gate) != 'APPROVED': fail('solo se reabre un gate APPROVED')
    n = len(r.reopen_gate(a.gate, a.actor, a.reason)); r.save(); print('%s reabierto; documentos devueltos a draft: %d' % (a.gate, n))


def cmd_reopen_task(r, a):
    _human(a.actor)
    if not str(a.reason or '').strip(): fail('el motivo es obligatorio')
    t = r.task(a.task)
    if r.tstat(a.task) != 'DONE': fail('solo se reabre una tarea DONE')
    prev = r.ledger['tasks'][a.task]['evidence']
    r.move(a.task, 'PENDING', actor=a.actor, reason=a.reason, evidence=[], previous_evidence=prev)
    _, dt = r._downstream(t['gate']); risk = {'since': now(), 'because': a.task, 'reason': a.reason}
    for k in dt:
        if k != a.task and r.tstat(k) == 'DONE': r.ledger['tasks'][k]['at_risk'] = risk
    if r.gstat(t['gate']) == 'APPROVED': r.reopen_gate(t['gate'], a.actor, 'tarea %s reabierta: %s' % (a.task, a.reason))
    r.save(); print(a.task, 'DONE -> PENDING')


def cmd_accept_risk(r, a):
    _human(a.actor)
    if not str(a.reason or '').strip(): fail('el motivo es obligatorio')
    if a.gate:
        r.gate(a.gate); x = r.gates[a.gate]
    else:
        r.task(a.task); x = r.ledger['tasks'][a.task]
    if not x.get('at_risk'): fail('no está en riesgo')
    x['risk_accepted'] = {'by': a.actor, 'at': now(), 'reason': a.reason, 'because': x['at_risk']['because']}; x['at_risk'] = None; r.save(); print('riesgo aceptado')


COMMANDS = {'status': cmd_status, 'check': cmd_check, 'start': cmd_start, 'complete': cmd_complete, 'update': cmd_update, 'submit-result': cmd_submit_result,
            'propose-gate': cmd_propose, 'approve-gate': cmd_approve, 'reopen-gate': cmd_reopen_gate, 'reopen-task': cmd_reopen_task, 'accept-risk': cmd_accept_risk}


def main(spec, argv=None):
    """Punto de entrada común. `spec`: plugin, orchestrator_root, build_plan(args); opcionales: plugin_version, pathmap_version, init_args(parser),
    init_meta(args), build_scope(args), gate_files(run, gate), extra_commands {nombre: (parser_fn, handler)}."""
    ap = argparse.ArgumentParser(prog='workflow.py', description='Orquestador ' + spec['plugin'] + ' (STD-RUN-001)'); sub = ap.add_subparsers(dest='cmd', required=True)
    def cmd(name, *args):
        p = sub.add_parser(name); p.add_argument('--workspace', default='.'); p.add_argument('--run-id', required=True)
        for flag, kw in args: p.add_argument(flag, **kw)
        return p
    ip = cmd('init')
    if spec.get('init_args'): spec['init_args'](ip)
    cmd('status'); cmd('check')
    cmd('start', ('--task', dict(required=True)))
    cmd('complete', ('--task', dict(required=True)), ('--evidence', dict(nargs='+', default=[])))
    cmd('update', ('--task', dict(required=True)), ('--to', dict(required=True)), ('--reason', dict(required=True)))
    cmd('submit-result', ('--result', dict(required=True)))
    cmd('propose-gate', ('--gate', dict(required=True)), ('--result', dict(required=True)), ('--check', dict(action='append', default=[])), ('--evidence', dict(action='append', default=[])))
    cmd('approve-gate', ('--gate', dict(required=True)), ('--actor', dict(required=True)), ('--evidence', dict(required=True)))
    cmd('reopen-gate', ('--gate', dict(required=True)), ('--actor', dict(required=True)), ('--reason', dict(required=True)))
    cmd('reopen-task', ('--task', dict(required=True)), ('--actor', dict(required=True)), ('--reason', dict(required=True)))
    ar = cmd('accept-risk', ('--actor', dict(required=True)), ('--reason', dict(required=True))); g = ar.add_mutually_exclusive_group(required=True)
    g.add_argument('--gate'); g.add_argument('--task')
    extra = spec.get('extra_commands') or {}
    for name, (pfn, _h) in extra.items(): pfn(cmd(name))
    a = ap.parse_args(argv)
    if a.cmd == 'init': return cmd_init(spec, a)
    r = Run(a.workspace, a.run_id, spec).open()
    (extra[a.cmd][1] if a.cmd in extra else COMMANDS[a.cmd])(r, a)
