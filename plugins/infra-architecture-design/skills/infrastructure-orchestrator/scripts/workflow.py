"""Local single-writer workflow engine. All plan mutations via this module or its CLI."""
from pathlib import Path
import argparse, json, os, tempfile, hashlib, datetime, uuid, sys
try: import yaml
except ImportError as e: raise ImportError("workflow.py requires PyYAML (pip install pyyaml)") from e
ROOT=Path(__file__).resolve().parents[1]
def _yaml(rel): return yaml.safe_load((ROOT/rel).read_text(encoding="utf8"))
_SM=_yaml("resources/state-machine.yaml")
STATES=set(_SM["states"])
TRANSITIONS={k:set(v) for k,v in _SM["transitions"].items()}
RESULT_STATUSES=tuple(_SM["specialist_result_statuses"])
SPECIALISTS={s["name"] for s in _yaml("resources/skill-registry.yaml")["skills"] if s["role"]=="specialist"}
MODES=("greenfield","brownfield","evolution")
def _pathmap():
    for d in Path(__file__).resolve().parents:
        f=d/"assets"/"pathmap.json"
        if f.is_file(): return json.loads(f.read_text(encoding="utf-8"))
    raise SystemExit("assets/pathmap.json no encontrado")
ORCH_ROOT=_pathmap()["orchestrator_root"].strip("/")  # campo orchestrator_root de pathmap.json
def run_dir(run_id,root="."):
    return Path(root)/ORCH_ROOT/run_id
def check_layout(plan_path):
    """STD-OKF-001: operational files live in <orchestrator_root>/<run-id>/."""
    base=Path(ORCH_ROOT).parts; parts=Path(plan_path).resolve().parts
    if len(parts)<len(base)+2 or tuple(parts[-len(base)-2:-2])!=base: raise ValueError(f"plan must live in {ORCH_ROOT}/<run-id>/ (use --run-id)")
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def _atomic(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".plan-")
    try:
        with os.fdopen(fd,"w",encoding="utf8") as f:
            json.dump(data,f,indent=2); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def _event(path,**kw):
    with Path(str(path)+".events.jsonl").open("a",encoding="utf8") as f:f.write(json.dumps(dict(kw,at=utc()))+"\n")
def _sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
# BEGIN okf-promote
# Bloque común (fuente: plugins/scripts/okf_promote_block.py; se copia con plugins/scripts/sync_promote.py; no editar a mano).
# Regla STD-OKF-001: un artefacto pasa a `status: stable` solo al aprobar el gate que lo cubre; vuelve a `draft` si el
# gate se reabre o si el archivo se edita después de la aprobación. Solo biblioteca estándar.
import hashlib as _okf_hl, re as _okf_re, pathlib as _okf_pl, datetime as _okf_dt, json as _okf_js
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

        if okf_set_status(f, 'stable'):
            okf_null_condition(f)
            recs.append({'path': _okf_rel(ws, f), 'sha256': okf_digest(f)})

    return recs
# END okf-promote
def default_graph(mode):
    if mode not in MODES: raise ValueError("mode")
    data=_yaml("assets/dependency-map.yaml")
    return [dict(t) for t in data["modes"][mode]["tasks"]],[dict(g) for g in data["gates"]]
def create(path,mode,task_specs=None,gate_specs=None):
    if mode not in MODES: raise ValueError("mode")
    if task_specs is None:
        task_specs,default_gates=default_graph(mode)
        if gate_specs is None: gate_specs=default_gates
    gate_specs=gate_specs or []
    ids=[x["id"] for x in task_specs]; gids=[g["id"] for g in gate_specs]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate tasks")
    if len(gids)!=len(set(gids)): raise ValueError("duplicate gates")
    for x in task_specs:
        if any(d not in ids or d==x["id"] for d in x.get("depends_on",[])): raise ValueError("invalid dependency")
        if any(g not in gids for g in x.get("requires_gates",[])): raise ValueError("unknown gate")
        if x.get("skill") and x["skill"] not in SPECIALISTS: raise ValueError("unknown skill")
    for g in gate_specs:
        if any(t not in ids for t in g.get("after",[])): raise ValueError("gate references unknown task")
    graph={x["id"]:x.get("depends_on",[]) for x in task_specs}
    done=set()
    def visit(k,stack):
        if k in stack: raise ValueError("dependency cycle")
        if k in done: return
        for d in graph[k]:visit(d,stack|{k})
        done.add(k)
    for k in ids:visit(k,set())
    tasks={x["id"]:dict(x,status="PENDING",execution_id=None,evidence=[],history=[]) for x in task_specs}
    gates={g["id"]:{"title":g.get("title",g["id"]),"after":g.get("after",[]),"status":"PENDING"} for g in gate_specs}
    plan={"id":"INPLAN-"+uuid.uuid4().hex[:12],"mode":mode,"revision":0,"owner":"infrastructure-orchestrator","tasks":tasks,"gates":gates,"updated_at":utc()}
    _atomic(path,plan);return plan
def load(path): return json.loads(Path(path).read_text(encoding="utf8"))
def _blockers(plan,t):
    out=[d for d in t.get("depends_on",[]) if plan["tasks"][d]["status"]!="COMPLETED"]
    return out+[g for g in t.get("requires_gates",[]) if plan["gates"].get(g,{}).get("status")!="APPROVED"]
def update(path,task_id,to,*,execution_id=None,evidence=None,reason=None,expected_revision=None,submitted=None):
    plan=load(path)
    if expected_revision is not None and plan["revision"]!=expected_revision:raise ValueError("stale revision")
    t=plan["tasks"][task_id]; old=t["status"]
    if to not in TRANSITIONS[old]:raise ValueError(f"invalid transition {old}->{to}")
    if to=="READY":
        if any(plan["tasks"][d]["status"]!="COMPLETED" for d in t.get("depends_on",[])):raise ValueError("dependencies incomplete")
        if any(plan["gates"].get(g,{}).get("status")!="APPROVED" for g in t.get("requires_gates",[])):raise ValueError("required gates not approved")
    if to=="IN_PROGRESS":
        if not execution_id:execution_id=uuid.uuid4().hex
        t["execution_id"]=execution_id
    elif old in ("IN_PROGRESS","IN_REVIEW") and execution_id!=t["execution_id"]:
        raise ValueError("stale execution id")
    if to=="COMPLETED":
        if not evidence:raise ValueError("evidence required")
        for entry in evidence:
            if not Path(entry["path"]).is_file():raise ValueError("evidence missing")
            if _sha(entry["path"])!=entry.get("sha256"):raise ValueError("evidence hash mismatch")
        t["evidence"]=evidence
    if to in ("BLOCKED","FAILED","SKIPPED") and not reason:raise ValueError("reason required")
    if submitted is not None:t["submitted"]=submitted
    t["status"]=to;t["history"].append({"at":utc(),"from":old,"to":to,"execution_id":execution_id,"reason":reason})
    plan["revision"]+=1;plan["updated_at"]=utc();_atomic(path,plan)
    _event(path,task=task_id,to=to,revision=plan["revision"])
    return plan
def refresh(path):
    """Move every PENDING task whose dependencies are COMPLETED and gates APPROVED to READY."""
    moved=[]
    for tid,t in load(path)["tasks"].items():
        if t["status"]=="PENDING" and not _blockers(load(path),t):
            update(path,tid,"READY");moved.append(tid)
    return moved
def ready(path):
    plan=load(path)
    return [tid for tid,t in plan["tasks"].items() if t["status"]=="READY"]
def approve_gate(path,gate,actor,evidence):
    if not actor or not evidence:raise ValueError("human approval evidence required")
    if not str(actor).startswith("human:"):raise ValueError("gate actor must be human:<id>")
    plan=load(path)
    if gate not in plan["gates"]:raise ValueError("unknown gate")
    pending=[t for t in plan["gates"][gate]["after"] if plan["tasks"][t]["status"]!="COMPLETED"]
    if pending:raise ValueError("tasks not completed: "+", ".join(pending))
    ws=_ws(path);plan["gates"][gate].update(status="APPROVED",actor=actor,evidence=evidence,at=utc());plan["gates"][gate].pop("at_risk",None)
    files=_gate_files(plan,gate);plan["gates"][gate]["artifacts"]=okf_promote(ws,files);_resync(plan,ws,files)
    plan["revision"]+=1;plan["updated_at"]=utc();_atomic(path,plan)
    _event(path,gate=gate,actor=actor,revision=plan["revision"])
    return plan
def submit_result(path,result_path):
    """Ingest a specialist task-result.yaml. A specialist may only report IN_REVIEW, BLOCKED or FAILED."""
    r=yaml.safe_load(Path(result_path).read_text(encoding="utf8")) or {}
    for k in ("task_id","execution_id","skill","status"):
        if not r.get(k):raise ValueError("result missing "+k)
    if r["status"] not in RESULT_STATUSES:raise ValueError("result status must be one of "+"/".join(RESULT_STATUSES))
    t=load(path)["tasks"].get(r["task_id"])
    if t is None:raise ValueError("unknown task")
    if t.get("skill") and t["skill"]!=r["skill"]:raise ValueError("skill mismatch")
    if r["status"]=="IN_REVIEW":
        arts=r.get("artifacts") or []
        if not arts:raise ValueError("artifacts required")
        for a in arts:
            if not Path(a["path"]).is_file():raise ValueError("artifact missing")
            if _sha(a["path"])!=a.get("sha256"):raise ValueError("artifact hash mismatch")
        return update(path,r["task_id"],"IN_REVIEW",execution_id=r["execution_id"],submitted={"artifacts":arts,"evidence":r.get("evidence") or [],"at":utc()})
    reason=r.get("blocked_reason") or "; ".join(map(str,r.get("errors") or []))
    return update(path,r["task_id"],r["status"],execution_id=r["execution_id"],reason=reason)
def _evidence(specs):
    return [{"path":p,"sha256":_sha(p)} for p in specs]
def _ws(path):
    """Raíz del proyecto: <raíz>/<orchestrator_root>/<run-id>/plan.json."""
    ps=Path(path).resolve().parents;n=len(Path(ORCH_ROOT).parts)+1
    return ps[n] if len(ps)>n else ps[0]
def _gate_files(plan,gate):
    """Archivos OKF de la evidencia de las tareas COMPLETED del gate (los declara la propia tarea, no se infieren por carpeta)."""
    return okf_collect([(Path(e["path"]).resolve(),None) for tid in plan["gates"][gate]["after"] for e in plan["tasks"][tid].get("evidence") or []])
def _resync(plan,ws,paths):
    """Cambiar `status` altera el hash del archivo: se actualiza el hash registrado en evidencia y entregas (sha256_at_completion conserva el original)."""
    ps={str(Path(p).resolve()) for p in paths}
    for t in plan["tasks"].values():
        for e in list(t.get("evidence") or [])+list((t.get("submitted") or {}).get("artifacts") or []):
            if str(Path(e["path"]).resolve()) in ps and Path(e["path"]).is_file():
                e.setdefault("sha256_at_completion",e.get("sha256")); e["sha256"]=_sha(e["path"])
def _downstream(plan,gate):
    ts={k for k,t in plan["tasks"].items() if gate in t.get("requires_gates",[])}
    while True:
        more={k for k,t in plan["tasks"].items() if k not in ts and set(t.get("depends_on",[]))&ts}
        if not more:return ts
        ts|=more
def _reopen(plan,ws,gate,actor,reason):
    """Anula la aprobación del gate: sus artefactos vuelven a draft y lo que depende de él queda en riesgo."""
    g=plan["gates"][gate];prev={k:g.get(k) for k in("actor","evidence","at")};demoted=okf_demote(ws,g.get("artifacts"))
    plan["gates"][gate]={"title":g.get("title",gate),"after":g.get("after",[]),"status":"PENDING","artifacts":[],"reopened":{"by":actor,"at":utc(),"reason":reason,"demoted":demoted,"previous":prev}}
    down=_downstream(plan,gate);risk={"since":utc(),"because":gate,"reason":reason}
    for k in down:
        if plan["tasks"][k]["status"]=="COMPLETED":plan["tasks"][k]["at_risk"]=risk
    for k,x in plan["gates"].items():
        if k!=gate and x["status"]=="APPROVED" and set(x.get("after",[]))&down:x["at_risk"]=risk
    _resync(plan,ws,[_okf_abs(ws,{"path":r}) for r in demoted])
    return demoted
def _sweep(path):
    """Un artefacto aprobado que se editó después de la aprobación invalida el gate que lo aprobó."""
    plan=load(path);ws=_ws(path);chg=False
    for k,x in list(plan["gates"].items()):
        if x["status"]=="APPROVED" and x.get("artifacts"):
            d=okf_drift(ws,x["artifacts"])
            if d:
                _reopen(plan,ws,k,"process:okf-drift","edición posterior a la aprobación: "+", ".join(d));chg=True
                print(f"AVISO: {k} reabierto por edición posterior a la aprobación: "+", ".join(d),file=sys.stderr)
    if chg:plan["revision"]+=1;plan["updated_at"]=utc();_atomic(path,plan)
def _human(actor,reason):
    if not str(actor or "").startswith("human:"):raise ValueError("gate actor must be human:<id>")
    if not reason or not str(reason).strip():raise ValueError("reason required")
def reopen_gate(path,gate,actor,reason):
    _human(actor,reason);plan=load(path)
    if plan["gates"].get(gate,{}).get("status")!="APPROVED":raise ValueError("only an APPROVED gate can be reopened")
    n=len(_reopen(plan,_ws(path),gate,actor,reason))
    plan["revision"]+=1;plan["updated_at"]=utc();_atomic(path,plan);_event(path,gate=gate,reopened_by=actor,revision=plan["revision"])
    return plan,n
def accept_risk(path,gate,actor,reason):
    _human(actor,reason);plan=load(path);x=plan["gates"].get(gate,{})
    if not x.get("at_risk"):raise ValueError("gate is not at risk")
    x["risk_accepted"]={"by":actor,"at":utc(),"reason":reason,"because":x["at_risk"]["because"]};x.pop("at_risk")
    plan["revision"]+=1;plan["updated_at"]=utc();_atomic(path,plan);_event(path,gate=gate,risk_accepted_by=actor,revision=plan["revision"])
    return plan
def main(argv=None):
    ap=argparse.ArgumentParser(prog="workflow.py",description=__doc__)
    sub=ap.add_subparsers(dest="cmd",required=True)
    def cmd(name,*args):
        p=sub.add_parser(name)
        p.add_argument("--run-id",help="run folder name; the plan is <orchestrator_root>/<run-id>/plan.json")
        p.add_argument("--root",default=".",help="project root that contains the orchestrator_root folder (default: current directory)")
        p.add_argument("--plan",help="explicit plan path; must still live in <orchestrator_root>/<run-id>/")
        for a,kw in args:p.add_argument(a,**kw)
        return p
    cmd("create",("--mode",dict(required=True,choices=MODES)),("--tasks",dict(help="JSON file with task specs; default: graph from assets/dependency-map.yaml")),("--gates",dict(help="JSON file with gate specs (only with --tasks)")))
    cmd("status"); cmd("ready"); cmd("refresh")
    cmd("update",("--task",dict(required=True)),("--to",dict(required=True,choices=sorted(STATES))),("--execution-id",dict()),("--reason",dict()),("--expected-revision",dict(type=int)),("--evidence",dict(nargs="*",default=[],help="paths; sha256 is computed")),("--use-submitted",dict(action="store_true",help="COMPLETED with the artifacts the specialist submitted")))
    cmd("submit-result",("--result",dict(required=True)))
    cmd("approve-gate",("--gate",dict(required=True)),("--actor",dict(required=True,help="human:<id>")),("--evidence",dict(required=True,help="approval reference, e.g. MR-42")))
    cmd("reopen-gate",("--gate",dict(required=True)),("--actor",dict(required=True,help="human:<id>")),("--reason",dict(required=True)))
    cmd("accept-risk",("--gate",dict(required=True)),("--actor",dict(required=True,help="human:<id>")),("--reason",dict(required=True)))
    a=ap.parse_args(argv)
    try:
        if a.run_id: a.plan=str(run_dir(a.run_id,a.root)/"plan.json")
        elif a.plan: check_layout(a.plan)
        else: raise ValueError("--run-id or --plan is required")
        if a.cmd!="create":_sweep(a.plan)
        if a.cmd=="submit-result" and Path(a.plan).resolve().parent not in Path(a.result).resolve().parents:
            raise ValueError("task result must be stored inside the run folder (e.g. <run>/task-results/)")
        if a.cmd=="create":
            tasks=json.loads(Path(a.tasks).read_text(encoding="utf8")) if a.tasks else None
            gates=json.loads(Path(a.gates).read_text(encoding="utf8")) if a.gates else None
            plan=create(a.plan,a.mode,tasks,gates); print(json.dumps({"id":plan["id"],"mode":plan["mode"],"tasks":list(plan["tasks"]),"gates":list(plan["gates"])},indent=2))
        elif a.cmd=="status":
            plan=load(a.plan); print(f"{plan['id']} mode={plan['mode']} revision={plan['revision']}")
            for tid,t in plan["tasks"].items():print(f"  {tid:<20} {t['status']:<12} {t.get('skill') or '-':<36} blockers={_blockers(plan,t) or '-'}")
            for gid,g in plan["gates"].items():print(f"  gate {gid:<34} {g['status']}"+(f" at_risk={g['at_risk']['because']}" if g.get("at_risk") else ""))
        elif a.cmd=="ready": print(json.dumps(ready(a.plan)))
        elif a.cmd=="refresh": print(json.dumps(refresh(a.plan)))
        elif a.cmd=="update":
            ev=_evidence(a.evidence)
            if a.use_submitted:ev=load(a.plan)["tasks"][a.task].get("submitted",{}).get("artifacts",[])
            plan=update(a.plan,a.task,a.to,execution_id=a.execution_id,evidence=ev or None,reason=a.reason,expected_revision=a.expected_revision); print(json.dumps({"task":a.task,"status":plan["tasks"][a.task]["status"],"revision":plan["revision"]}))
        elif a.cmd=="submit-result":
            plan=submit_result(a.plan,a.result); print(json.dumps({"revision":plan["revision"]}))
        elif a.cmd=="approve-gate":
            plan=approve_gate(a.plan,a.gate,a.actor,a.evidence); print(json.dumps({"gate":a.gate,"status":plan["gates"][a.gate]["status"],"revision":plan["revision"]}))
        elif a.cmd=="reopen-gate":
            plan,n=reopen_gate(a.plan,a.gate,a.actor,a.reason); print(json.dumps({"gate":a.gate,"status":plan["gates"][a.gate]["status"],"demoted":n,"revision":plan["revision"]}))
        elif a.cmd=="accept-risk":
            plan=accept_risk(a.plan,a.gate,a.actor,a.reason); print(json.dumps({"gate":a.gate,"risk_accepted":True,"revision":plan["revision"]}))
    except (ValueError,KeyError,FileNotFoundError) as e:
        print("ERROR: "+str(e),file=sys.stderr); return 1
    return 0
if __name__=="__main__": sys.exit(main())
