#!/usr/bin/env python3
"""Núcleo común de los orquestadores (STD-RUN-001). Requiere PyYAML.

Fuente única: paquete iap-kbm-core (plugins/scripts/iap_kbm_core). Los plugins lo importan; no se copia.
Cada plugin declara un `spec` (grafo y particularidades) y llama a `run_core.main(spec)`.
"""
import argparse, datetime as _rc_dt, hashlib as _rc_hl, json as _rc_json, os as _rc_os, shutil as _rc_sh, sys, tempfile as _rc_tmp, uuid as _rc_uuid
import yaml as _rc_yaml
try:
    from .validate_okf import validate_okf_file
    _has_validate = True
except ImportError:
    _has_validate = False
    def validate_okf_file(f, **kw): return []

# BEGIN okf-promote
# Bloque común (fuente: plugins/scripts/okf_promote_block.py; se copia con plugins/scripts/sync_promote.py; no editar a mano).
# Regla STD-OKF-001: un artefacto pasa a `status: stable` solo al aprobar el gate que lo cubre; vuelve a `draft` si el
# gate se reabre o si el archivo se edita después de la aprobación. Solo biblioteca estándar.
import hashlib as _okf_hl, re as _okf_re, pathlib as _okf_pl, datetime as _okf_dt, json as _okf_js


# --- Procedencia Git (repo, rama, commit) ---------------------------------------------------------
# Cada run y cada aprobación de gate registran contra qué revisión del repositorio se trabajó. Nunca
# falla: sin git o fuera de un repositorio devuelve {'available': False, 'reason': ...}.
import re as _gp_re, subprocess as _gp_sp


def _git(ws, *args):
    out = _gp_sp.run(['git', '-C', str(ws), *args], capture_output=True, text=True, timeout=15)
    if out.returncode != 0: raise RuntimeError(out.stderr.strip() or 'git %s falló' % args[0])
    return out.stdout.strip()


def _safe_remote(url):
    """Quita credenciales de una URL remota (https://user:token@host/... -> https://host/...)."""
    return _gp_re.sub(r'^(\w+://)[^/@]+@', r'\1', url or '') or None


def git_provenance(ws):
    try:
        top = _git(ws, 'rev-parse', '--show-toplevel')
        sha = _git(ws, 'rev-parse', 'HEAD')
    except (OSError, RuntimeError, _gp_sp.SubprocessError) as e:
        return {'available': False, 'reason': str(e)[:200] or type(e).__name__}
    def opt(*args):
        try: return _git(ws, *args) or None
        except (OSError, RuntimeError, _gp_sp.SubprocessError): return None
    branch = opt('symbolic-ref', '--short', '-q', 'HEAD')  # None en HEAD desacoplado
    # Cambios sin commit fuera de .iap_kbm/ y del candado del workflow (los escribe el propio run).
    dirty = opt('status', '--porcelain', '--', '.', ':(exclude).iap_kbm', ':(exclude).iap-kbm-workflow.lock')
    try: rel = _okf_pl.Path(ws).resolve().relative_to(_okf_pl.Path(top).resolve()).as_posix()
    except ValueError: rel = None
    return {'available': True, 'repository': _safe_remote(opt('config', '--get', 'remote.origin.url')),
            'branch': branch, 'commit_sha': sha, 'dirty': bool(dirty), 'path_in_repo': rel}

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


def _okf_volatile(lines):
    """Quita del frontmatter las claves que cambian al aprobar (`status`, `verified`): no forman parte del contenido aprobado."""
    out, skip = [], False
    for l in lines:
        if skip and (l[:1] in (' ', '\t', '-') or not l.strip()): continue
        skip = False
        if l.startswith('status:'): continue
        if l.startswith('verified:'): skip = True; continue
        out.append(l)
    return out


def okf_digest(path):
    """Digest del contenido aprobado: el archivo sin `status` ni `verified`. Promover o registrar `verified` no lo cambia; editar el resto sí."""
    b = _okf_pl.Path(path).read_bytes(); m = _OKF_FM.match(b)
    if not m: return _okf_hl.sha256(b).hexdigest()
    fm = '\n'.join(_okf_volatile(m.group(1).decode('utf-8').split('\n')))
    return _okf_hl.sha256(b[:m.start(1)] + fm.encode('utf-8') + b[m.end(1):]).hexdigest()


def okf_add_verified(path, entry):
    """Añade `entry` ({by, at, gate, evidence}) a `verified` del frontmatter conservando las entradas previas (historial)."""
    p = _okf_pl.Path(path); b = p.read_bytes(); m = _OKF_FM.match(b)
    if not m: return False
    lines = m.group(1).decode('utf-8').split('\n'); cr = '\r' if lines and lines[0].endswith('\r') else ''
    keep, prev, i = [], [], 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('verified:'):
            rest = l[len('verified:'):].strip(); i += 1
            if rest in ('', '[]', 'null', '~'): pass
            else: prev += ['  - ' + _okf_js.dumps(x, ensure_ascii=False) + cr for x in _okf_js.loads(rest)]
            while i < len(lines) and lines[i][:1] in (' ', '\t', '-'): prev.append(lines[i]); i += 1
            continue
        keep.append(l); i += 1
    keep += ['verified:' + cr] + prev + ['  - ' + _okf_js.dumps(entry, ensure_ascii=False) + cr]
    p.write_bytes(b[:m.start(1)] + '\n'.join(keep).encode('utf-8') + b[m.end(1):]); return True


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
    """Rutas registradas cuyo contenido cambió (o ya no existe) desde la aprobación. Acepta el digest actual y el SHA
    del archivo completo de registros anteriores a `verified`."""
    out = []
    for r in recs or []:
        f = _okf_abs(ws, r)
        if not f.is_file() or r['sha256'] not in (okf_digest(f), okf_sha(f)): out.append(r['path'])
    return out


def okf_check_promotable(ws, path, force=False):
    """Verifica si un archivo puede ser promovido a stable sin riesgo epistémico.
    Retorna (is_promotable: bool, errors: list[str]).
    Levanta ValueError si no es promotable y force=False.

    Valida:
    - x-condition bloqueante (has-assumptions, incomplete, conflict-detected, etc)
    - Cuerpo vacío, TBD/TODO/FIXME, filas de tabla vacías
    - sources[] no vacío y referencias a status stable
    """
    p = _okf_pl.Path(path).resolve()
    ws = _okf_pl.Path(ws).resolve()
    errors = []

    # Leer contenido
    try:
        content = p.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        errors.append(f"Cannot read file: {e}")
        return False, errors

    # Parsear frontmatter y cuerpo
    m = _OKF_FM.match(content.encode('utf-8'))
    if not m:
        errors.append("No frontmatter found")
        return False, errors

    fm_text = m.group(1).decode('utf-8', 'replace')
    body = content[m.end():].strip()

    # 1. Verificar x-condition bloqueante (CA-01.1)
    cond_match = _okf_re.search(r'^x-condition:\s*([A-Za-z_-]+)', fm_text, _okf_re.M)
    condition = cond_match.group(1) if cond_match else 'clean'
    blocking_conditions = {'has-assumptions', 'incomplete', 'conflict-detected', 'waived-upstream', 'not_ready', 'not-ready', 'blocked', 'conditional'}
    if condition in blocking_conditions:
        errors.append(f"x-condition '{condition}' is blocking promotion")

    # 2. Verificar cuerpo vacío o con TBD/TODO (CA-01.2)
    # Excluir bloques de código
    body_no_code = _okf_re.sub(r'```[\s\S]*?```', '', body)

    # Buscar encabezados sin contenido (## Heading\n\n sin párrafo después)
    empty_headings = _okf_re.findall(r'^(##+ [^\n]+)\s*\n\s*(?=##|\Z|TBD|TODO|FIXME|XXX|\?{3})', body_no_code, _okf_re.M)
    if empty_headings:
        for heading in empty_headings:
            errors.append(f"Empty heading: '{heading}'")

    # Buscar marcadores bloqueantes
    markers = [('TBD', 'TBD'), ('TODO', 'TODO'), ('FIXME', 'FIXME'), ('XXX', 'XXX'),
               ('por definir', 'por definir'), ('pendiente de definir', 'pendiente de definir'),
               ('\\?{3}', '???'), ('\\[completar\\]', '[completar]'), ('\\[pendiente\\]', '[pendiente]')]
    for pattern, label in markers:
        if _okf_re.search(pattern, body_no_code, _okf_re.I):
            errors.append(f"Blocking marker found: '{label}'")
            break

    # Buscar filas de tabla completamente vacías
    table_rows = _okf_re.findall(r'^\|.*\|.*$', body_no_code, _okf_re.M)
    for row in table_rows:
        if _okf_re.match(r'^\|\s*\|\s*\|+\s*$', row):
            errors.append(f"Empty table row")

    # 3. Verificar sources (CA-01.3)
    types_requiring_sources = {'US', 'BR', 'RCP', 'ADR', 'FDT', 'SVC', 'WEB', 'MOB', 'QTD', 'QTE', 'AT'}
    types_allowing_no_sources = {'SOL'}

    type_match = _okf_re.search(r'^type:\s*([A-Za-z_-]+)', fm_text, _okf_re.M)
    doc_type = type_match.group(1) if type_match else None

    if doc_type and doc_type not in types_allowing_no_sources:
        sources_match = _okf_re.search(r'^sources:\s*\[\s*\]', fm_text, _okf_re.M)
        if sources_match:
            errors.append(f"Type '{doc_type}' requires non-empty sources list")

    # 4. Verificar que fuentes referenciadas existan y sean stable
    source_refs = _okf_re.findall(r'resource:\s*([^\n\r,]+)', fm_text)
    for ref_path_str in source_refs:
        ref_path_str = ref_path_str.strip().strip('"\'')
        try:
            ref_path = ws / ref_path_str
            if not ref_path.is_file():
                errors.append(f"Source not found: '{ref_path_str}'")
            else:
                ref_type, ref_status = okf_meta(ref_path)
                if ref_status and ref_status != 'stable':
                    errors.append(f"Source '{ref_path_str}' has status '{ref_status}' (requires 'stable')")
        except Exception as e:
            errors.append(f"Error checking source '{ref_path_str}': {e}")

    # Decidir resultado
    is_promotable = len(errors) == 0 or force

    if not is_promotable:
        raise ValueError(f"Promote blocked for {_okf_rel(ws, p)}: {'; '.join(errors)}")

    return is_promotable, errors


def okf_promote(ws, files, force=False):
    """Pone status: stable tras verificar con okf_check_promotable().
    Retorna registros [{path, sha256}] del contenido aprobado.
    """
    recs = []
    for f in files:
        try:
            is_promotable, errors = okf_check_promotable(ws, f, force=force)
        except ValueError:
            if not force:
                raise
            is_promotable = False

        if is_promotable and okf_set_status(f, 'stable'):
            okf_null_condition(f)
            recs.append({'path': _okf_rel(ws, f), 'sha256': okf_digest(f)})

    return recs
# END okf-promote


SCHEMA = '1.0.0'
TASK_STATES = ('PENDING', 'IN_PROGRESS', 'IN_REVIEW', 'DONE', 'BLOCKED', 'FAILED', 'SKIPPED')
START_FROM = ('PENDING', 'BLOCKED', 'FAILED')
RESULT_STATES = ('IN_REVIEW', 'BLOCKED', 'FAILED')
PROPOSAL_RESULTS = ('READY', 'CONDITIONAL', 'NOT_READY', 'UNCERTAIN', 'BLOCKED')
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
        from iap_kbm_core.recovery import replace_with_retry as _rc_replace
        _rc_replace(tmp, p)
    finally:
        if _rc_os.path.exists(tmp): _rc_os.unlink(tmp)


def _rel(base, p):
    p = _okf_pl.Path(p).resolve()
    return p.relative_to(_okf_pl.Path(base).resolve()).as_posix() if p.is_relative_to(_okf_pl.Path(base).resolve()) else p.as_posix()


# run.yaml no guarda la ruta absoluta de la máquina que creó el run: el workspace es siempre la carpeta que
# contiene .iap_kbm/, así que el run se puede mover, clonar o revisar en otra máquina sin rutas rotas.
WORKSPACE_ROOT = '.'


def _ws_ref(r, ref):
    """Una referencia a un archivo dentro del workspace se guarda relativa a él; URLs, IDs y rutas externas no cambian."""
    q = _okf_pl.Path(ref)
    try:
        if q.is_absolute() and q.resolve().is_relative_to(_okf_pl.Path(r.ws).resolve()):
            return q.resolve().relative_to(_okf_pl.Path(r.ws).resolve()).as_posix()
    except (OSError, ValueError):
        pass
    return ref


def _human(actor):
    if not str(actor or '').startswith('human:') or len(str(actor)) <= len('human:'): fail('el actor debe ser human:<id>')


class Run:
    """Run abierto: archivos YAML cargados y operaciones comunes. `spec` lo declara cada plugin."""

    def __init__(self, ws, run_id, spec):
        if not ID_RE.match(run_id or ''): fail('run-id inválido (letras, números, punto, guion, guion bajo; 1–100)')
        self.ws = _okf_pl.Path(ws).resolve(); self.id = run_id; self.spec = spec
        self.dir = self.ws / spec['orchestrator_root'].strip('/') / run_id

    pending_evidence = ()   # evidencia aportada en el comando en curso (review/complete); la lee el hook task_checks

    def f(self, name): return self.dir / name

    def open(self):
        from .recovery import recover
        recover(self.dir)
        if not self.f('run.yaml').is_file(): fail('no existe el run ' + self.id)
        self.run, self.plan, self.ledger, self.gates = (_load(self.f(n)) for n in ('run.yaml', 'plan.yaml', 'ledger.yaml', 'gates.yaml'))
        self.validate_contract()
        from .approval_recovery import finish
        finish(self)
        self.sync_run_status(); self.sweep(); return self

    def validate_contract(self):
        from .run_contract import validate, ContractError
        try:
            validate(self.run, self.plan, self.ledger, self.gates, self.id, self.spec['plugin'], SCHEMA)
            _check_plan(self.plan)
        except ContractError as exc:
            fail('STD-RUN-001: ' + str(exc))

    def save(self, *names):
        self.validate_contract()
        from .recovery import commit
        commit(self.dir, {n + '.yaml': _rc_yaml.safe_dump(getattr(self, n), sort_keys=False, allow_unicode=True)
                          for n in names or ('ledger', 'gates')})
        if not names or {'ledger', 'gates'} & set(names): self.sync_run_status()

    def sync_run_status(self):
        """Marca run.yaml como DONE cuando todas las tareas están DONE/SKIPPED y los gates APPROVED/OMITTED,
        y lo devuelve a IN_PROGRESS si una reapertura (reopen-task/reopen-gate) deshace el cierre."""
        if not isinstance(self.run, dict) or self.run.get('status') not in ('IN_PROGRESS', 'DONE'): return
        tasks = [t for t in (self.ledger.get('tasks') or {}).values() if isinstance(t, dict)]
        gates = [g for g in (self.gates or {}).values() if isinstance(g, dict)]
        closed = bool(tasks) and all(t.get('status') in ('DONE', 'SKIPPED') for t in tasks) and all(g.get('status') in ('APPROVED', 'OMITTED') for g in gates)
        new = 'DONE' if closed else 'IN_PROGRESS'
        if new == self.run['status']: return
        self.run['status'] = new; _save(self.f('run.yaml'), self.run); self.event(run_status=new)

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

    def move(self, tid, to, actor=None, reason=None, **extra):
        actor = actor or 'process:run-core'
        e = self.ledger['tasks'][tid]; old = e['status']
        self.ledger['history'].append({'task': tid, 'from': old, 'to': to, 'at': now(), 'actor': actor, 'reason': reason})
        if to in ('DONE', 'SKIPPED'): extra.setdefault('finished_at', now())
        elif old in ('DONE', 'SKIPPED'): extra.setdefault('finished_at', None)   # reabierta: ya no está cerrada
        e.update(status=to, updated_at=now(), **extra); self.event(task=tid, to=to)
        if to == 'DONE' and e.get('first_started_at'):
            # Cierre de la tarea: mide sus tokens. Best-effort: si falla, la tarea se cierra igual y queda constancia en events.jsonl.
            try: measure_task(self, tid)
            except (OSError, ValueError) as ex: self.event(task=tid, usage_error=type(ex).__name__)

    # ---- promoción a stable y reapertura (STD-OKF-001 v0.4.0) ----
    def gate_files(self, gid):
        hook = self.spec.get('gate_files')
        if hook: return hook(self, gid)
        g = self.gate(gid); order = [x['id'] for x in self.plan['gates']]; later = {o['type'] for x in self.plan['tasks'] if order.index(x['gate']) > order.index(gid) for o in x.get('outputs', [])}
        ts = [t for t in self.plan['tasks'] if t['gate'] == gid]
        types = {o['type'] for t in ts for o in t.get('outputs', [])} - later
        outs = [(self.ws / o['path'], o['type']) for t in ts for o in t.get('outputs', []) if o['type'] in types]
        prod = {t['id'] for t in self.plan['tasks'] if any(o['type'] in types for o in t.get('outputs', []))}  # incluye al gate anterior que ya produjo el tipo
        started = [h['at'] for h in self.ledger['history'] if h['to'] == 'IN_PROGRESS' and h['task'] in prod]
        return okf_collect(outs, okf_since(started))

    def produced(self, gid):
        hook = self.spec.get('produced')
        if hook: return hook(self, gid)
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
            recorded = (x.get('artifacts') or []) + ((x.get('waiver') or {}).get('artifacts') or [])
            if x.get('status') == 'APPROVED' and recorded:
                d = okf_drift(self.ws, recorded)
                if d:
                    self.reopen_gate(gid, 'process:okf-drift', 'edición posterior a la aprobación: ' + ', '.join(d)); chg = True
                    print('AVISO: %s reabierto por edición posterior a la aprobación: %s' % (gid, ', '.join(d)), file=sys.stderr)
        if chg: self.save()

    def problems(self):
        out = plan_problems(self.plan)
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
        if self.spec.get('check_extra'): out += self.spec['check_extra'](self)
        return out


# ------------------------------ comandos ------------------------------
def plan_problems(plan):
    """Errores estructurales del plan: ids duplicados, referencias inexistentes, ciclos de dependencia y ciclos de gates."""
    ids = [t['id'] for t in plan['tasks']]; gids = [g['id'] for g in plan['gates']]; out = []
    if not ids or len(ids) != len(set(ids)) or len(gids) != len(set(gids)): return ['ids vacíos o duplicados en el plan']
    by = {t['id']: t for t in plan['tasks']}
    for t in plan['tasks']:
        if t['gate'] not in gids or any(d not in by or d == t['id'] for d in t.get('depends_on', [])) or any(g not in gids for g in t.get('requires_gates', [])): out.append('referencia inválida en ' + t['id'])
    for g in plan['gates']:
        if any(t not in by for t in g.get('after', [])) or any(r not in gids for r in g.get('requires', [])): out.append('referencia inválida en ' + g['id'])
    if out: return out
    for t in plan['tasks']:
        rg = t.get('requires_gates', [])
        if not rg: continue
        top = max(gids.index(g) for g in rg)
        if gids.index(t['gate']) <= top: out.append('gate cycle: %s entra en %s pero cierra %s' % (t['id'], gids[top], t['gate']))
        out += ['gate cycle: %s depende de un gate posterior al suyo vía %s' % (t['id'], d) for d in t.get('depends_on', []) if gids.index(by[d]['gate']) > gids.index(t['gate'])]
    seen, stack = set(), set()
    def visit(k):
        if k in stack: out.append('ciclo de dependencias en ' + k); return
        if k in seen: return
        stack.add(k); [visit(d) for d in by[k].get('depends_on', [])]; stack.discard(k); seen.add(k)
    [visit(k) for k in by]
    return out


def _check_plan(plan):
    p = plan_problems(plan)
    if p: fail(p[0])


def cmd_init(spec, a):
    r = Run(a.workspace, a.run_id, spec)
    if r.dir.exists(): fail('el run ya existe: ' + a.run_id)
    plan = spec['build_plan'](a); plan = dict({'schema_version': SCHEMA, 'run_id': a.run_id, 'revision': 0}, **plan); _check_plan(plan)
    for g in plan['gates']:
        g.setdefault('requires', []); g.setdefault('after', []); g.setdefault('proposal', 'optional')
        if g.get('omitted') and not str((g['omitted'] or {}).get('justification', '')).strip(): fail('el gate %s se omite sin justificación' % g['id'])
    r.dir.mkdir(parents=True)
    _save(r.f('plan.yaml'), plan)
    _save(r.f('ledger.yaml'), {'schema_version': SCHEMA, 'tasks': {t['id']: {'status': 'PENDING', 'execution_id': None, 'evidence': [], 'at_risk': None, 'updated_at': now(), 'first_started_at': None, 'finished_at': None, 'execution_count': 0} for t in plan['tasks']}, 'history': []})
    _save(r.f('gates.yaml'), {g['id']: ({'status': 'OMITTED', 'omitted': g['omitted'], 'artifacts': []} if g.get('omitted') else {'status': 'PENDING', 'proposal': None, 'decision': None, 'artifacts': [], 'at_risk': None}) for g in plan['gates']})
    meta = spec['init_meta'](a) if spec.get('init_meta') else {}
    meta = dict(meta, git=git_provenance(r.ws)) if 'git' not in meta else meta
    _save(r.f('run.yaml'), {'schema_version': SCHEMA, 'run_id': a.run_id, 'plugin': spec['plugin'], 'plugin_version': spec.get('plugin_version'), 'pathmap_version': spec.get('pathmap_version'),
                            'workspace_root': WORKSPACE_ROOT, 'created_at': now(), 'status': 'IN_PROGRESS', 'meta': meta})
    if spec.get('build_scope'): _save(r.f('scope.yaml'), spec['build_scope'](a))
    for t in plan['tasks']: (r.dir / 'tasks' / t['id'] / 'evidence').mkdir(parents=True)
    for g in plan['gates']: (r.dir / 'gates' / g['id'] / 'evidence').mkdir(parents=True)
    r.event(run=a.run_id, init=True); print('Run %s creado en %s' % (a.run_id, r.dir))


def cmd_status(r, a):
    print(_rc_yaml.safe_dump({'run': r.id, 'ready': r.ready(), 'tasks': {k: dict(status=v['status'], **({'at_risk': v['at_risk']['because']} if v.get('at_risk') else {})) for k, v in r.ledger['tasks'].items()},
                              'gates': {k: dict(status=v['status'], **({'at_risk': v['at_risk']['because']} if v.get('at_risk') else {})) for k, v in r.gates.items()}}, sort_keys=False, allow_unicode=True))


def cmd_check(r, a):
    # CA-03.3: check --ci detecta derivación SHA256
    if getattr(a, 'ci', False):
        drift = []
        for gid, g in r.gates.items():
            if g['status'] == 'APPROVED':
                for art in g.get('artifacts', []) + (g.get('waiver') or {}).get('artifacts', []):
                    drift_items = okf_drift(r.ws, [art])
                    if drift_items:
                        drift.append({'artifact': art['path'], 'gate': gid, 'reason': 'SHA256 changed or missing'})
        if drift:
            print('Derivación detectada en %d artefactos stable:' % len(drift))
            for d in drift:
                print('  - %s (gate %s): %s' % (d['artifact'], d['gate'], d['reason']))
            sys.exit(1)
        print('OK: No hay derivación SHA256 detectada en artefactos stable')
        return
    p = r.problems(); print(_rc_yaml.safe_dump({'problems': p, 'gates_at_risk': [k for k, v in r.gates.items() if v.get('at_risk')], 'tasks_at_risk': [k for k, v in r.ledger['tasks'].items() if v.get('at_risk')]}, allow_unicode=True))
    if p: sys.exit(1)


def cmd_start(r, a):
    t = r.task(a.task)
    if r.tstat(a.task) not in START_FROM: fail('la tarea está %s' % r.tstat(a.task))
    b = r.blockers(t)
    if b: fail('bloqueada por: ' + ', '.join(b))
    e = r.ledger['tasks'][a.task]
    r.move(a.task, 'IN_PROGRESS', actor=a.actor, execution_id=_rc_uuid.uuid4().hex, at_risk=None,
           first_started_at=e.get('first_started_at') or now(), execution_count=(e.get('execution_count') or 0) + 1,
           claude_session=_rc_os.environ.get('CLAUDE_CODE_SESSION_ID') or r.ledger['tasks'][a.task].get('claude_session') or None); r.save(); print(a.task, '-> IN_PROGRESS')


def _stash(r, tid, files):
    out = []; d = r.dir / 'tasks' / tid / 'evidence'
    for src in files:
        s = _okf_pl.Path(src); s = (s if s.is_absolute() else r.ws / s).resolve()
        if not s.is_file(): fail('evidencia inexistente: ' + str(src))
        if not s.is_relative_to(r.ws): fail('la evidencia debe estar dentro del workspace: ' + str(src))
        dst = d / s.name; n = 1
        while dst.exists() and _sha(dst) != _sha(s): n += 1; dst = d / ('%s-%d%s' % (s.stem, n, s.suffix))
        if not dst.exists(): _rc_sh.copyfile(s, dst)
        out.append({'path': _rel(r.dir, dst), 'sha256': _sha(dst), 'source': _rel(r.ws, s)})
    return out


def _task_checks(r, tid, to):
    """Hook `task_checks(run, task, to)` del plugin: lista de errores (salidas ausentes o vacías, validadores propios)."""
    h = r.spec.get('task_checks')
    errs = h(r, r.task(tid), to) if h else []
    if errs: fail('; '.join(errs))


def cmd_review(r, a):
    r.task(a.task)
    if r.tstat(a.task) != 'IN_PROGRESS': fail('la tarea está %s' % r.tstat(a.task))
    if not a.evidence: fail('review exige al menos una evidencia')
    r.pending_evidence = list(a.evidence); _task_checks(r, a.task, 'IN_REVIEW'); ev = _stash(r, a.task, a.evidence); r.move(a.task, 'IN_REVIEW', actor=a.actor, reason=a.reason, evidence=ev); r.save(); print(a.task, '-> IN_REVIEW;', len(ev), 'evidencia(s)')


def cmd_complete(r, a):
    r.task(a.task); ok = ('IN_REVIEW',) if r.spec.get('require_review') else ('IN_PROGRESS', 'IN_REVIEW')
    if r.tstat(a.task) not in ok: fail('la tarea está %s%s' % (r.tstat(a.task), '; debe pasar por revisión (review)' if r.spec.get('require_review') else ''))
    if not a.evidence: fail('complete exige al menos una evidencia')
    # CA-03.1: Validar outputs antes de DONE
    task_spec = r.spec.get('tasks', {}).get(a.task, {})
    for out in task_spec.get('outputs', []):
        out_path = r.ws / out.get('path', '')
        if out_path.is_file():
            errs = validate_okf_file(str(out_path), strict_kb=True)
            if errs:
                fail('Validación OKF fallida en %s: %s' % (out['path'], errs[0]))
    r.pending_evidence = list(a.evidence); _task_checks(r, a.task, 'DONE'); ev = r.ledger['tasks'][a.task]['evidence'] + _stash(r, a.task, a.evidence); r.move(a.task, 'DONE', actor=a.actor, reason=a.reason, evidence=ev, at_risk=None); r.save(); print(a.task, '-> DONE;', len(ev), 'evidencia(s)')


def _auto_attach(r, tid):
    """Enlaza la sesión de Claude Code del entorno a la tarea IN_PROGRESS que aún no tiene sesión (p. ej. iniciada desde el visor).
    Sin sesión en el entorno, o si la tarea ya tiene una, no hace nada."""
    sid = _rc_os.environ.get('CLAUDE_CODE_SESSION_ID') or ''
    if not tid or tid not in r.ledger.get('tasks', {}) or not _okf_re.match(r'^[0-9a-fA-F-]{8,64}$', sid): return
    t = r.ledger['tasks'][tid]
    if t.get('status') != 'IN_PROGRESS' or t.get('claude_session'): return
    t['claude_session'] = sid; r.save(); r.event(task=tid, session_attached=True, auto=True)


def cmd_attach(r, a):
    """Vincula la sesión de Claude Code que ejecuta la tarea (sin cambiar su estado). Debe ejecutarse desde esa sesión."""
    r.task(a.task)
    if r.tstat(a.task) != 'IN_PROGRESS': fail('la tarea está %s; solo se vincula una tarea IN_PROGRESS' % r.tstat(a.task))
    sid = _rc_os.environ.get('CLAUDE_CODE_SESSION_ID') or ''
    if not _okf_re.match(r'^[0-9a-fA-F-]{8,64}$', sid): fail('no hay sesión de Claude Code en el entorno (CLAUDE_CODE_SESSION_ID)')
    r.ledger['tasks'][a.task]['claude_session'] = sid; r.save(); r.event(task=a.task, session_attached=True)
    print(a.task, 'vinculada a la sesión', sid)


def cmd_update(r, a):
    r.task(a.task)
    if a.to not in ('BLOCKED', 'FAILED', 'SKIPPED'): fail('use BLOCKED, FAILED o SKIPPED')
    if not str(a.reason or '').strip(): fail('el motivo es obligatorio')
    if r.tstat(a.task) in ('DONE', 'SKIPPED'): fail('la tarea está %s' % r.tstat(a.task))
    r.move(a.task, a.to, actor=a.actor, reason=a.reason); r.save(); print(a.task, '->', a.to)


def cmd_submit_result(r, a):
    res = _load(a.result)
    for k in ('task_id', 'execution_id', 'status'):
        if not res.get(k): fail('el resultado no declara ' + k)
    tid = res['task_id']; r.task(tid); _auto_attach(r, tid)
    if res['status'] not in RESULT_STATES: fail('un especialista solo informa ' + '/'.join(RESULT_STATES))
    if r.tstat(tid) != 'IN_PROGRESS' or res['execution_id'] != r.ledger['tasks'][tid]['execution_id']: fail('resultado de una ejecución que no está vigente')
    if res['status'] == 'IN_REVIEW':
        arts = res.get('artifacts') or []
        if not arts: fail('IN_REVIEW exige artifacts')
        for x in arts:
            p = r.ws / x['path']
            if not p.is_file() or _sha(p) != x.get('sha256'): fail('artefacto ausente o con hash distinto: ' + x['path'])
    _save(r.dir / 'tasks' / tid / 'result.yaml', dict(res, recorded_at=now()))
    r.move(tid, res['status'], actor=a.actor, reason=res.get('blocked_reason') or '; '.join(map(str, res.get('errors') or [])) or None); r.save(); print(tid, '->', res['status'])


def gate_evidence_dir(r, gid):
    r.gate(gid)
    expected = r.dir.resolve() / 'gates' / gid / 'evidence'
    if expected.resolve() != expected or not expected.is_relative_to(r.dir.resolve()):
        fail('ruta de evidencia de gate insegura: ' + gid)
    return expected


def cmd_gate_evidence_path(r, a):
    print(str(gate_evidence_dir(r, a.gate)))


def validate_gate_evidence(r, gid, refs):
    root = gate_evidence_dir(r, gid)
    for ref in refs:
        p = _okf_pl.Path(ref)
        p = p if p.is_absolute() else r.ws / p
        if not p.is_file() or not p.resolve().is_relative_to(root):
            fail('evidencia de gate fuera de ruta autorizada o inexistente: ' + str(ref) + '; use ' + str(root))


def cmd_propose(r, a):
    g = r.gate(a.gate)
    if r.gstat(a.gate) in ('APPROVED', 'OMITTED'): fail('el gate está %s' % r.gstat(a.gate))
    if a.result not in PROPOSAL_RESULTS: fail('resultado inválido: ' + '/'.join(PROPOSAL_RESULTS))
    refs = [_ws_ref(r, e.strip()) for e in a.evidence if e.strip()]
    if a.result == 'READY' and (not refs or not a.check): fail('READY exige al menos un check y una evidencia')
    if r.spec.get('strict_gate_evidence'): validate_gate_evidence(r, a.gate, refs)
    prop = {'result': a.result, 'checks': a.check, 'evidence_refs': refs, 'recorded_at': now()}
    _save(r.dir / 'gates' / a.gate / 'proposal.yaml', prop); r.gates[a.gate].update(status='PROPOSED', proposal=prop, decision=None); r.save()
    r.event(gate=a.gate, proposed=a.result); print('Propuesta %s registrada para %s; requiere decisión humana.' % (a.result, a.gate))


# ---- excepción upstream (CA-04.3): el gate se aprueba, los documentos marcados siguen en draft ----
_WAIVED_RE = _okf_re.compile(rb'^x-condition:[ \t]*["\']?waived-upstream\b', _okf_re.M)


def _upstream_marked(path):
    m = _OKF_FM.match(_okf_pl.Path(path).read_bytes())
    return bool(m and _WAIVED_RE.search(m.group(1)))


def _waived_upstream_of(r, gid):
    """Gates previos (transitivos por `requires`) aprobados bajo excepción."""
    seen, todo = set(), list(r.gate(gid).get('requires', []))
    while todo:
        k = todo.pop()
        if k not in seen: seen.add(k); todo += r.gate(k).get('requires', [])
    return sorted(k for k in seen if r.gates[k].get('waiver'))


def _check_gate_files(r, gid, waive):
    """Separa los documentos del gate en (a promover, exceptuados) y falla ante cualquier otro impedimento."""
    inherited = _waived_upstream_of(r, gid); promote, waived = [], []
    for f in r.gate_files(gid):
        errors = okf_check_promotable(r.ws, f, force=True)[1]; marked = _upstream_marked(f); name = _okf_rel(r.ws, f)
        if marked and waive:
            other = [e for e in errors if not e.startswith(("x-condition 'waived-upstream'", "Source '"))]
            if other: fail('Gate artifact no promotable (%s): %s' % (name, other[0]))
            waived.append(f); continue
        if inherited and not marked:
            fail('%s hereda la excepción upstream de %s: marque x-condition: waived-upstream y apruebe con --waive-upstream' % (name, ', '.join(inherited)))
        if errors:
            hint = ' (si la línea base aún no es stable, apruebe con --waive-upstream "<justificación>")' if marked else ''
            fail('Gate artifact no promotable (%s): %s%s' % (name, errors[0], hint))
        promote.append(f)
    if waive and not waived: fail('no hay documentos waived-upstream que exceptuar en ' + gid)
    return promote, waived


def cmd_approve(r, a):
    g = r.gate(a.gate); x = r.gates[a.gate]
    if x['status'] in ('APPROVED', 'OMITTED'): fail('el gate ya está %s' % x['status'])
    _human(a.actor)
    waive = getattr(a, 'waive_upstream', None)
    if waive is not None:
        if a.gate not in r.spec.get('waivable_gates', ()): fail('el gate %s no admite --waive-upstream' % a.gate)
        if not waive.strip(): fail('--waive-upstream exige una justificación')
    if not str(a.evidence or '').strip(): fail('la referencia de decisión no puede estar vacía')
    pend = [q for q in g.get('requires', []) if not r.gate_ok(q)]
    if pend: fail('gates previos sin aprobar: ' + ', '.join(pend))
    pend = [t for t in g.get('after', []) if r.tstat(t) != 'DONE']
    if pend: fail('tareas sin DONE: ' + ', '.join(pend))
    if g.get('proposal') == 'required' and not (x.get('proposal') and x['proposal']['result'] == 'READY'): fail('el gate exige una propuesta READY')
    if x.get('proposal') and x['proposal']['result'] != 'READY': fail('la propuesta vigente no es READY')
    if r.spec.get('strict_gate_evidence') and x.get('proposal'):
        validate_gate_evidence(r, a.gate, x['proposal'].get('evidence_refs', []))
    if r.spec.get('approve_checks'): r.spec['approve_checks'](r, a.gate)
    ev = a.evidence; p = _okf_pl.Path(a.evidence); p = p if p.is_absolute() else r.ws / p
    if p.is_file() and p.resolve().is_relative_to(r.ws): ev = _stash_gate(r, a.gate, p)
    else:
        mode = r.spec.get('gate_evidence', 'any')
        if mode == 'file': fail('la evidencia debe ser un archivo existente dentro del workspace: ' + str(a.evidence))
        if mode == 'file-or-ref' and not _okf_re.match(r.spec.get('evidence_ref_re', r'^(https?://\S+|[A-Za-z][A-Za-z0-9]*-\d+)$'), str(a.evidence)):
            fail('la evidencia debe ser un archivo existente o una referencia (URL o ID como MR-12): ' + str(a.evidence))
    # CA-03.2: Validar artifacts antes de promoción
    files, waived = _check_gate_files(r, a.gate, waive is not None)
    waiver = None
    if waive is not None:
        waiver = {'type': 'upstream', 'justification': waive.strip(), 'by': a.actor, 'at': now(),
                  'artifacts': [{'path': _okf_rel(r.ws, f), 'sha256': okf_digest(f)} for f in waived]}
    # Persist a recoverable approval intent before modifying knowledge artifacts.
    from .approval_recovery import prepare, finish
    prepare(r, a.gate, a.actor, ev, files, waiver)
    finish(r)
    print('%s APPROVED (declaración registrada; la identidad no se autentica)' % a.gate)
    if waiver: print('Excepción upstream registrada: %d documento(s) siguen en draft' % len(waived))
    return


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


# ------------------------------ migración de runs anteriores ------------------------------
_TASK_MAP = {'NEEDS_REVIEW': 'IN_REVIEW', 'READY': 'PENDING'}


def _read_legacy(d, n):
    s = (d / n).read_text(encoding='utf-8-sig')
    return _rc_json.loads(s) if n.endswith('.json') else _rc_yaml.safe_load(s)


def _rel_ws(path, ws):
    q = _okf_pl.Path(path)
    if ws and q.is_absolute() and q.is_relative_to(ws): return q.relative_to(ws).as_posix()
    return str(path)


def _adapt_family_a(p, g):
    """Plan de la familia A (y B con entry_gate): tareas con entry_gate/output_paths -> tareas con requires_gates/outputs."""
    gl = g['gates'] if isinstance(g['gates'], list) else [dict(v, id=k) for k, v in g['gates'].items()]
    inc = [x['id'] for x in gl if x['status'] != 'OMITTED']
    tasks = [{'id': t['id'], 'skill': t['skill'], 'gate': t['gate'], 'depends_on': t['depends_on'], 'requires_gates': [t['entry_gate']],
              'outputs': [{'type': o, 'path': _rel_ws(t['output_paths'][o], p.get('workspace_root'))} for o in t['outputs']]} for t in p['tasks']]
    plan_gates = []
    for x in gl:
        e = {'id': x['id'], 'title': x['id'], 'after': [t['id'] for t in tasks if t['gate'] == x['id']], 'proposal': 'optional',
             'requires': [inc[inc.index(x['id']) - 1]] if x['id'] in inc and inc.index(x['id']) > 0 else []}
        if x['status'] == 'OMITTED': e['omitted'] = {'justification': p.get('omission_justification') or 'migrado'}
        plan_gates.append(e)
    return tasks, plan_gates, {k: p.get(k) for k in ('scenario', 'omitted_gates', 'omission_justification') if p.get(k) is not None}


def _legacy_entries(files, adapt=_adapt_family_a):
    """Lector de runs anteriores con ledger `entries[]` y gate-register `gates[]` (JSON o YAML). `adapt(plan, gates)` -> (tareas, gates del plan, meta)."""
    def reader(d, ws, spec=None):
        p, l, g = (_read_legacy(d, n) for n in files[:3])
        tasks, plan_gates, meta = (spec or {}).get('legacy_adapt', adapt)(p, g)
        led = {'schema_version': SCHEMA, 'tasks': {}, 'history': []}
        for e in l['entries']:
            led['tasks'][e['task_id']] = {'status': _TASK_MAP.get(e['status'], e['status']), 'execution_id': None, 'evidence': [{'source': x} for x in e.get('evidence', []) if isinstance(x, str)],
                                          'at_risk': e.get('at_risk'), 'updated_at': e.get('updated_at') or now(), **({'previous_attempts': e['attempt']} if e.get('attempt') else {})}
        for h in l['history']:
            led['history'].append({'task': h['task_id'], 'from': _TASK_MAP.get(h['from'], h['from']), 'to': _TASK_MAP.get(h['to'], h['to']), 'at': h['at'], 'actor': h.get('actor'), 'reason': h.get('reason')})
        gs = {}; omitted = {x['id']: x.get('omitted') for x in plan_gates}
        for x in g['gates']:
            if x['status'] == 'OMITTED': gs[x['id']] = {'status': 'OMITTED', 'omitted': omitted.get(x['id']) or {'justification': 'migrado'}, 'artifacts': []}; continue
            if x['status'] == 'APPROVED':
                gs[x['id']] = {'status': 'APPROVED', 'proposal': None, 'decision': {'actor': x['approver'], 'evidence': (x.get('evidence') or [None])[0], 'at': x['decided_at'], 'actor_authenticated_by_script': False},
                               'artifacts': x.get('artifacts') or [], 'at_risk': x.get('at_risk')}
            else:
                gs[x['id']] = {'status': 'REOPENED' if x.get('reopened') else 'PENDING', 'proposal': None, 'decision': None, 'artifacts': [], 'at_risk': None}
            if x.get('reopened'): gs[x['id']]['reopened'] = x['reopened']
            if x.get('risk_accepted'): gs[x['id']]['risk_accepted'] = x['risk_accepted']
        scope = _read_legacy(d, 'scope-manifest.yaml') if (d / 'scope-manifest.yaml').is_file() else None
        return ({'schema_version': SCHEMA, 'run_id': p['run_id'], 'revision': 0, 'tasks': tasks, 'gates': plan_gates}, led, gs, meta, p.get('pathmap_version'), p.get('workspace_root'), scope)
    return reader


def _legacy_gatemap(d, ws, spec=None):
    """Runs de ssp-closure/ux-design: execution-plan.json con tareas por gate, gate-register.json con `gates{}`, (ux) plan-status.json."""
    p = _read_legacy(d, 'execution-plan.json'); g = _read_legacy(d, 'gate-register.json'); m = _read_legacy(d, 'run-manifest.json')
    ps = _read_legacy(d, 'plan-status.json')['tasks'] if (d / 'plan-status.json').is_file() else {}
    tasks, plan_gates, led, gs = [], [], {'schema_version': SCHEMA, 'tasks': {}, 'history': []}, {}
    order = [t['gate'] for t in p['tasks']]
    for t in p['tasks']:
        old = [x for x in t.get('depends_on', [])]
        tasks.append({'id': t['id'], 'skill': t['skill'], 'gate': t['gate'], 'depends_on': [], 'requires_gates': old, 'outputs': []})
        plan_gates.append({'id': t['gate'], 'title': t['gate'], 'after': [t['id']], 'requires': old, 'proposal': 'required'})
    for t in p['tasks']:
        rec = g['gates'][t['gate']]; st = 'DONE' if rec.get('approved') else {'IN_PROGRESS': 'IN_PROGRESS', 'DONE': 'DONE', 'FAILED': 'FAILED', 'BLOCKED': 'BLOCKED'}.get((ps.get(t['id']) or {}).get('status'), 'PENDING')
        led['tasks'][t['id']] = {'status': st, 'execution_id': None, 'evidence': [], 'at_risk': None, 'updated_at': now(), 'migrated': True}
    for k, rec in g['gates'].items():
        prop = rec.get('proposal'); prop = dict(prop, recorded_at=prop.get('recorded_at')) if prop else None
        ap = rec.get('approval') or {}
        if rec.get('approved'):
            gs[k] = {'status': 'APPROVED', 'proposal': prop, 'decision': {'actor': ap.get('actor_declaration'), 'evidence': ap.get('decision_evidence_ref'), 'at': ap.get('recorded_at'), 'actor_authenticated_by_script': False},
                     'artifacts': rec.get('artifacts') or [], 'at_risk': rec.get('at_risk')}
        else:
            gs[k] = {'status': 'REOPENED' if rec.get('reopened') else ('PROPOSED' if prop else 'PENDING'), 'proposal': prop, 'decision': None, 'artifacts': [], 'at_risk': None}
        if rec.get('reopened'): gs[k]['reopened'] = rec['reopened']
        if rec.get('risk_accepted'): gs[k]['risk_accepted'] = rec['risk_accepted']
    meta = {k: v for k, v in m.items() if k not in ('schema_version', 'run_id', 'plugin', 'created_at', 'status', 'pathmap_version')}
    plan = {'schema_version': SCHEMA, 'run_id': m['run_id'], 'revision': 0, 'tasks': tasks, 'gates': plan_gates}
    if spec and spec.get('legacy_adapt'): spec['legacy_adapt'](plan, g)
    return plan, led, gs, meta, m.get('pathmap_version'), None, None


LEGACY = {'family-a': (_legacy_entries(('execution-plan.json', 'task-ledger.json', 'gate-register.json')), ('execution-plan.json', 'task-ledger.json', 'gate-register.json')),
          'family-b': (_legacy_entries(('execution-plan.yaml', 'task-ledger.yaml', 'gate-register.yaml')), ('execution-plan.yaml', 'task-ledger.yaml', 'gate-register.yaml', 'scope-manifest.yaml')),
          'family-d': (_legacy_gatemap, ('execution-plan.json', 'gate-register.json', 'run-manifest.json', 'plan-status.json'))}


def cmd_migrate(spec, a):
    r = Run(a.workspace, a.run_id, spec)
    if (r.dir / 'run.yaml').is_file(): fail('el run ya usa STD-RUN-001')
    kind = spec.get('legacy'); formats = dict(LEGACY, **(spec.get('legacy_formats') or {}))
    if kind not in formats: fail('este plugin no declara un formato anterior que migrar')
    reader, files = formats[kind]; optional = ('scope-manifest.yaml', 'plan-status.json')
    if not all((r.dir / n).is_file() for n in files if n not in optional): fail('no hay un run anterior en ' + str(r.dir))
    plan, led, gs, meta, pm, wsr, scope = reader(r.dir, r.ws, spec); _check_plan(plan)
    for t in plan['tasks']:
        (r.dir / 'tasks' / t['id'] / 'evidence').mkdir(parents=True, exist_ok=True); ev = []
        for x in led['tasks'][t['id']]['evidence']:
            src = r.ws / x['source']; dst = r.dir / 'tasks' / t['id'] / 'evidence' / _okf_pl.Path(x['source']).name
            if src.is_file(): _rc_sh.copyfile(src, dst); ev.append({'path': _rel(r.dir, dst), 'sha256': _sha(dst), 'source': x['source']})
            else: ev.append({'path': _rel(r.dir, dst), 'sha256': None, 'source': x['source'], 'missing': True})
        led['tasks'][t['id']]['evidence'] = ev
    for g in plan['gates']: (r.dir / 'gates' / g['id'] / 'evidence').mkdir(parents=True, exist_ok=True)
    (r.dir / 'legacy').mkdir(); moved = [n for n in files if (r.dir / n).is_file()]
    for n in moved: _rc_sh.move(str(r.dir / n), str(r.dir / 'legacy' / n))
    for k, x in gs.items():
        if x.get('proposal'): _save(r.dir / 'gates' / k / 'proposal.yaml', x['proposal'])
        if x.get('decision'): _save(r.dir / 'gates' / k / 'decision.yaml', x['decision'])
    for n, o in (('plan', plan), ('ledger', led), ('gates', gs)): _save(r.f(n + '.yaml'), o)
    if scope is not None: _save(r.f('scope.yaml'), scope)
    _save(r.f('migration.yaml'), {'from': kind, 'at': now(), 'actor': a.actor or 'process:run-core', 'legacy_files': moved,
                                  'notes': ['NEEDS_REVIEW->IN_REVIEW; READY->PENDING; NOT_READY/PENDING_APPROVAL->PENDING', 'la evidencia de tareas se copió a tasks/<Tx>/evidence (missing: true si el archivo ya no existe)',
                                            'las tareas de un gate ya aprobado sin ledger propio se marcan DONE (migrated: true) y su evidencia apunta a este archivo']})
    for tid, e in led['tasks'].items():
        if e.get('migrated') and e['status'] == 'DONE' and not e['evidence']: e['evidence'] = [{'path': 'migration.yaml', 'sha256': _sha(r.f('migration.yaml')), 'source': 'migration'}]
    _save(r.f('ledger.yaml'), led)
    _save(r.f('run.yaml'), {'schema_version': SCHEMA, 'run_id': a.run_id, 'plugin': spec['plugin'], 'plugin_version': spec.get('plugin_version'), 'pathmap_version': pm,
                            'workspace_root': WORKSPACE_ROOT, 'created_at': now(), 'status': 'IN_PROGRESS', 'migrated_from': kind, 'meta': meta})
    r.event(run=a.run_id, migrated=kind); print('Run %s migrado a STD-RUN-001 (originales en legacy/)' % a.run_id)


USAGE_FIELDS = ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')


def _instant(s):
    """Instante ISO (con 'Z' o desfase) como datetime con zona."""
    d = _rc_dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    return d if d.tzinfo else d.astimezone()


def _transcript(sid, base=None):
    """Transcript (.jsonl) de una sesión de Claude Code, o None. Carpeta: CLAUDE_CONFIG_DIR o ~/.claude, bajo projects/."""
    if not sid or not _okf_re.match(r'^[0-9a-fA-F-]{8,64}$', sid): return None
    root = _okf_pl.Path(base or _rc_os.environ.get('CLAUDE_CONFIG_DIR') or _okf_pl.Path.home() / '.claude') / 'projects'
    hits = sorted(root.glob('*/%s.jsonl' % sid)) if root.is_dir() else []
    return hits[0] if hits else None


COUNT_FIELDS = USAGE_FIELDS + ('thinking_tokens', 'messages')


def _usage_counts(u):
    d = {k: int(u.get(k) or 0) for k in USAGE_FIELDS}
    d['thinking_tokens'] = int((u.get('output_tokens_details') or {}).get('thinking_tokens') or 0)
    return d


def transcript_usage(path, start, end):
    """Suma el uso de los mensajes del asistente con marca de tiempo en [start, end]. Cada mensaje cuenta una vez:
    el transcript repite la línea por cada bloque de contenido, con el mismo message.id. Devuelve los totales y
    `by_model`: el mismo uso desglosado por modelo y esfuerzo (campos `message.model` y `effort` de cada mensaje)."""
    msgs = {}
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            if '"usage"' not in line: continue
            try: o = _rc_json.loads(line)
            except ValueError: continue
            m = o.get('message') if isinstance(o.get('message'), dict) else {}
            if o.get('type') != 'assistant' or not isinstance(m.get('usage'), dict) or not o.get('timestamp'): continue
            if start <= _instant(o['timestamp']) <= end:
                msgs[m.get('id') or o.get('uuid')] = (m['usage'], m.get('model') or 'desconocido', o.get('effort') or 'desconocido')
    rows = {}
    for u, model, effort in msgs.values():
        r = rows.setdefault((model, effort), dict.fromkeys(COUNT_FIELDS, 0))
        for k, v in _usage_counts(u).items(): r[k] += v
        r['messages'] += 1
    tot, by_model = dict.fromkeys(COUNT_FIELDS, 0), []
    for (model, effort), r in sorted(rows.items(), key=lambda kv: -kv[1]['output_tokens']):
        for k in COUNT_FIELDS: tot[k] += r[k]
        by_model.append(dict(model=model, effort=effort, **r))
    return dict(tot, by_model=by_model)


def measure_task(r, tid):
    """Escribe tasks/<id>/usage.yaml: uso del transcript de la sesión enlazada entre first_started_at y finished_at
    (o ahora, si la tarea sigue abierta). Sin sesión o sin transcript, registra el motivo. Lo llama el cierre a DONE."""
    t = r.ledger['tasks'][tid]
    start, end_raw = _instant(t['first_started_at']), t.get('finished_at')
    closed_at = _instant(end_raw) if end_raw else None
    # finished_at y now() se guardan al segundo, y los mensajes del transcript con milisegundos: en una tarea cerrada
    # la ventana admite un segundo más, para no dejar fuera el mensaje que ejecuta el cierre.
    window_end = closed_at + _rc_dt.timedelta(seconds=1) if closed_at else _rc_dt.datetime.now().astimezone()
    duration = int(((closed_at or window_end) - start).total_seconds())
    rec = {'task': tid, 'session': t.get('claude_session'), 'started_at': t['first_started_at'], 'finished_at': end_raw,
           'closed': bool(end_raw), 'duration_seconds': duration, 'measured_at': now(), 'source': 'claude-code-transcript'}
    path = _transcript(t.get('claude_session'))
    if path is None: rec.update(usage=None, reason='sin sesión enlazada' if not t.get('claude_session') else 'transcript no encontrado')
    else:
        try: rec['usage'] = transcript_usage(path, start, window_end)
        except (OSError, ValueError) as ex: rec.update(usage=None, reason='transcript ilegible: ' + type(ex).__name__)
    _save(r.dir / 'tasks' / tid / 'usage.yaml', rec)
    return rec


def cmd_usage(r, a):
    """Tokens y duración por tarea (ver measure_task). Muestra un resumen por tarea."""
    ids = [a.only_task] if a.only_task else list(r.ledger['tasks'])
    for tid in ids:
        r.task(tid)
        if not r.ledger['tasks'][tid].get('first_started_at'): print(tid, '-> sin iniciar'); continue
        rec = measure_task(r, tid); u = rec['usage'] or {}
        print(tid, '-> %ss; mensajes=%s; entrada=%s; salida=%s; caché_lectura=%s; caché_escritura=%s%s' % (
            rec['duration_seconds'], u.get('messages', '—'), u.get('input_tokens', '—'), u.get('output_tokens', '—'),
            u.get('cache_read_input_tokens', '—'), u.get('cache_creation_input_tokens', '—'), '' if rec['closed'] else ' (abierta)'))
        if rec['usage'] is None: print('  ' + rec['reason'])


COMMANDS = {'gate-evidence-path': cmd_gate_evidence_path,'usage': cmd_usage, 'status': cmd_status, 'check': cmd_check, 'start': cmd_start, 'review': cmd_review, 'complete': cmd_complete, 'update': cmd_update, 'submit-result': cmd_submit_result,
            'attach-session': cmd_attach, 'propose-gate': cmd_propose, 'approve-gate': cmd_approve, 'reopen-gate': cmd_reopen_gate, 'reopen-task': cmd_reopen_task, 'accept-risk': cmd_accept_risk}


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
    cmd('status'); cmd('check', ('--ci', dict(action='store_true', help='Modo CI: detectar derivación SHA256 (CA-03.3)')))
    act = ('--actor', dict(default=None, help='human:<id>, team:<id> o process:<id>'))
    cmd('start', ('--task', dict(required=True)), act)
    cmd('review', ('--task', dict(required=True)), ('--evidence', dict(nargs='+', default=[])), act, ('--reason', dict(default=None)))
    cmd('complete', ('--task', dict(required=True)), ('--evidence', dict(nargs='+', default=[])), act, ('--reason', dict(default=None)))
    cmd('update', ('--task', dict(required=True)), ('--to', dict(required=True)), ('--reason', dict(required=True)), act)
    cmd('submit-result', ('--result', dict(required=True)), act)
    cmd('attach-session', ('--task', dict(required=True)))
    cmd('gate-evidence-path', ('--gate', dict(required=True)))
    cmd('propose-gate', ('--gate', dict(required=True)), ('--result', dict(required=True)), ('--check', dict(action='append', default=[])), ('--evidence', dict(action='append', default=[])))
    cmd('approve-gate', ('--gate', dict(required=True)), ('--actor', dict(required=True)), ('--evidence', dict(required=True)),
        ('--waive-upstream', dict(default=None, metavar='JUSTIFICACION', help='aprobar sin promover los documentos waived-upstream (CA-04.3)')))
    cmd('reopen-gate', ('--gate', dict(required=True)), ('--actor', dict(required=True)), ('--reason', dict(required=True)))
    cmd('reopen-task', ('--task', dict(required=True)), ('--actor', dict(required=True)), ('--reason', dict(required=True)))
    ar = cmd('accept-risk', ('--actor', dict(required=True)), ('--reason', dict(required=True))); g = ar.add_mutually_exclusive_group(required=True)
    g.add_argument('--gate'); g.add_argument('--task')
    cmd('migrate-run', ('--actor', dict(default=None)))
    cmd('usage', ('--only-task', dict(dest='only_task', default=None, help='solo esta tarea; por defecto, todas')))
    extra = spec.get('extra_commands') or {}
    for name, (pfn, _h) in extra.items(): pfn(cmd(name))
    a = ap.parse_args(argv)
    from .locking import workspace_lock
    with workspace_lock(a.workspace):
        if a.cmd == 'init': return cmd_init(spec, a)
        if a.cmd == 'migrate-run': return cmd_migrate(spec, a)
        r = Run(a.workspace, a.run_id, spec).open()
        if a.cmd != 'attach-session' and getattr(a, 'task', None): _auto_attach(r, a.task)
        (extra[a.cmd][1] if a.cmd in extra else COMMANDS[a.cmd])(r, a)
