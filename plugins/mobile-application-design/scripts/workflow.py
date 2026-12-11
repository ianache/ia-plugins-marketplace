#!/usr/bin/env python3
"""Control de plan/gates; no ejecuta skills ni autentica aprobadores.

Comandos: init, status, start, complete, approve (alias approve-gate), check.
"""
import argparse, datetime, json, sys
from pathlib import Path
SKILLS=['mobile-application-reconstruction-analyzer','mobile-architecture-designer','mobile-navigation-state-designer','mobile-api-offline-integration-designer','mobile-evolution-release-planner','mobile-development-handoff']
PM=json.loads((Path(__file__).resolve().parents[1]/'assets'/'pathmap.json').read_text(encoding='utf-8'))  # fuente unica: assets/pathmap.json
GATES=['G1','G2','G3','G4','G5','G6']
SCENARIOS={'greenfield':[1,2,3,5],'brownfield':[0,1,2,3,5],'evolution':[0,1,2,3,4,5]}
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

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,d): p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def roots(workspace,run_id):
    ws=Path(workspace).resolve()
    return ws/PM['orchestrator_root'].strip('/')/run_id, ws/PM['deliverable_root'].format(run_id=run_id).strip('/')
def init(workspace,run_id,scenario):
    scenario=scenario.lower()
    if scenario not in SCENARIOS: raise ValueError('escenario inválido: '+scenario)
    if not run_id.replace('-','').replace('_','').isalnum(): raise ValueError('run-id inválido')
    op,design=roots(workspace,run_id)
    if op.exists(): raise FileExistsError('run-id ya existe')
    op.mkdir(parents=True);design.mkdir(parents=True,exist_ok=True)
    tasks=[{'skill':SKILLS[i],'gate':GATES[i],'status':'pending','outputs':[]} for i in SCENARIOS[scenario]]
    state={'run_id':run_id,'scenario':scenario,'gates':{'G0':{'status':'pending_human_review'}},'tasks':tasks}
    save(op/'state.json',state)
    save(op/'execution-plan.json',{'tasks':tasks,'design_root':str(design)})
    save(op/'gate-register.json',state['gates'])
    save(op/'scope-manifest.yaml',{'schema_version':'2.0','run_id':run_id,'scenario':scenario,'sources':[],'missing_sources':['Agregar fuentes aprobadas (DSP/SSP, KB, repositorios) antes de aprobar G0']})
    print(json.dumps({'operational':str(op),'deliverables':str(design),'tasks':len(tasks)},indent=2))
def scope_ready(op):
    # G0 solo se aprueba con alcance y fuentes verificadas en scope-manifest.yaml (requiere PyYAML)
    try: import yaml
    except ImportError: sys.exit('PyYAML es necesario para aprobar G0: python -m pip install PyYAML')
    f=op/'scope-manifest.yaml'
    if not f.is_file(): sys.exit('Falta scope-manifest.yaml; G0 no se puede aprobar')
    m=yaml.safe_load(f.read_text(encoding='utf-8')) or {}
    src=m.get('sources')
    if not isinstance(src,list) or not src or not all(isinstance(x,str) and x.strip() for x in src): sys.exit('G0 requiere sources completas en scope-manifest.yaml')
    if m.get('missing_sources'): sys.exit('G0 bloqueado: hay missing_sources pendientes en scope-manifest.yaml')
def load(workspace,run_id):
    op,design=roots(workspace,run_id)
    if not (op/'state.json').is_file(): sys.exit('Unknown run')
    return op,design,json.loads((op/'state.json').read_text(encoding='utf-8'))
def persist(op,s):
    save(op/'state.json',s); save(op/'gate-register.json',s['gates'])
    save(op/'execution-plan.json',{'tasks':s['tasks'],'design_root':json.loads((op/'execution-plan.json').read_text(encoding='utf-8'))['design_root']})
def approved(s,g): return s['gates'].get(g,{}).get('status')=='approved'
def task_of(s,skill):
    t=next((t for t in s['tasks'] if t['skill']==skill),None)
    if not t: sys.exit('Task not part of scenario')
    return t
def approve(op,s,gate,actor,evidence):
    if not actor.strip().startswith('human:') or not evidence.strip(): sys.exit('Actor (human:<nombre>) and evidence required')
    if gate=='G0': scope_ready(op)
    else:
        t=next((t for t in s['tasks'] if t['gate']==gate),None)
        if not t or t['status']!='done': sys.exit('Gate task incomplete or skipped')
    s['gates'][gate]={'status':'approved','actor':actor,'evidence':evidence,'at':now()}
def start(s,skill):
    t=task_of(s,skill)
    if t['status']!='pending': sys.exit('Task not pending')
    i=s['tasks'].index(t); prior='G0' if i==0 else s['tasks'][i-1]['gate']
    if not approved(s,prior): sys.exit('Prerequisite gate not approved: '+prior)
    t['status']='in_progress'; t.pop('at_risk',None)
def complete(s,design,skill,evidence):
    t=task_of(s,skill)
    if t['status']!='in_progress': sys.exit('Task not in progress')
    ev=Path(evidence)
    if not ev.is_file() or not ev.resolve().is_relative_to(design.resolve()): sys.exit('Evidence must be existing file inside design/mobile/<run-id>')
    t.update(status='done',outputs=[str(ev)]); t.pop('at_risk',None)
def _gate_files(s,design,gate):
    """Entregables del gate: los archivos del pathmap (`output_files`) de la skill de cada tarea y su evidencia de cierre."""
    targets=[]
    for t in s['tasks']:
        if t['gate']==gate:
            targets+=[(design/rel,None) for rel,sk in PM['output_files'].items() if sk==t['skill']]+[(o,None) for o in t.get('outputs',[])]
    return okf_collect(targets)
def _order(s): return ['G0']+[t['gate'] for t in s['tasks']]
def _reopen(ws,s,gate,actor,reason):
    """Anula la aprobación del gate: sus artefactos vuelven a draft y los gates posteriores aprobados quedan en riesgo."""
    g=s['gates'][gate];prev={k:g.get(k) for k in ('actor','evidence','at')}
    demoted=okf_demote(ws,g.get('artifacts'))
    s['gates'][gate]={'status':'pending_human_review','artifacts':[],'reopened':{'by':actor,'at':now(),'reason':reason,'demoted':demoted,'previous':prev}}
    o=_order(s)
    for k,x in s['gates'].items():
        if k in o and o.index(k)>o.index(gate) and x.get('status')=='approved': x['at_risk']={'since':now(),'because':gate,'reason':reason}
    return demoted
def _sweep(ws,s):
    """Un artefacto aprobado que se editó después de la aprobación invalida el gate que lo aprobó."""
    chg=False
    for k,g in list(s['gates'].items()):
        if g.get('status')=='approved' and g.get('artifacts'):
            d=okf_drift(ws,g['artifacts'])
            if d:
                _reopen(ws,s,k,'process:okf-drift','edición posterior a la aprobación: '+', '.join(d));chg=True
                print('AVISO: %s reabierto por edición posterior a la aprobación: %s'%(k,', '.join(d)),file=sys.stderr)
    return chg
def _human(actor):
    if not actor.strip().startswith('human:'): sys.exit('La decisión debe ser human:<nombre>')
def reopen_gate(ws,s,gate,actor,reason):
    _human(actor)
    if s['gates'].get(gate,{}).get('status')!='approved': sys.exit('Solo se reabre un gate approved')
    return len(_reopen(ws,s,gate,actor,reason))
def reopen_task(ws,s,skill,actor,reason):
    _human(actor);t=task_of(s,skill)
    if t['status']!='done': sys.exit('Solo se reabre una tarea done')
    i=s['tasks'].index(t);t.update(status='pending',outputs=[])
    for x in s['tasks'][i+1:]:
        if x['status']=='done': x['at_risk']={'since':now(),'because':skill,'reason':reason}
    if s['gates'].get(t['gate'],{}).get('status')=='approved': _reopen(ws,s,t['gate'],actor,'tarea %s reabierta: %s'%(skill,reason))
    return [x['skill'] for x in s['tasks'][i+1:] if x.get('at_risk')]
def accept_risk(s,gate,actor,reason):
    _human(actor);g=s['gates'].get(gate,{})
    if not g.get('at_risk'): sys.exit('El gate no está en riesgo')
    g['risk_accepted']={'by':actor,'at':now(),'reason':reason,'because':g['at_risk']['because']};g.pop('at_risk')
def check(s):
    bad=[t['skill'] for t in s['tasks'] if t['status']=='done' and not approved(s,t['gate'])]
    return {'gates_at_risk':[k for k,g in s['gates'].items() if g.get('at_risk')],'tasks_at_risk':[t['skill'] for t in s['tasks'] if t.get('at_risk')],'unapproved_completed_gates':bad,'ready_for_handoff':approved(s,'G0') and all(t['status']=='done' and approved(s,t['gate']) for t in s['tasks'])}
def main(argv=None):
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    for command in ('init','status','start','complete','approve','check','reopen-gate','reopen-task','accept-risk'):
        a=sub.add_parser(command,aliases=['approve-gate'] if command=='approve' else []); a.add_argument('--workspace',default='.'); a.add_argument('--run-id',required=True)
        if command=='init': a.add_argument('--scenario',type=str.lower,choices=list(SCENARIOS),required=True)
        if command in ('start','complete'): a.add_argument('--task',required=True,choices=SKILLS)
        if command=='complete': a.add_argument('--evidence',required=True)
        if command in ('reopen-gate','accept-risk'): a.add_argument('--gate',required=True,choices=['G0',*GATES])
        if command=='reopen-task': a.add_argument('--task',required=True,choices=SKILLS)
        if command in ('reopen-gate','reopen-task','accept-risk'): a.add_argument('--actor',required=True); a.add_argument('--reason',required=True)
        if command=='approve': a.add_argument('--gate',required=True,choices=['G0',*GATES]); a.add_argument('--actor',required=True); a.add_argument('--evidence',required=True)
    a=p.parse_args(argv); cmd='approve' if a.command=='approve-gate' else a.command
    if cmd=='init': init(a.workspace,a.run_id,a.scenario); return
    op,design,s=load(a.workspace,a.run_id); ws=Path(a.workspace).resolve()
    if _sweep(ws,s): persist(op,s)
    if cmd=='status': print(json.dumps(s,indent=2,ensure_ascii=False)); return
    if cmd=='check': print(json.dumps(check(s))); return
    if cmd=='reopen-gate': print(a.gate,'reabierto; artefactos devueltos a draft:',reopen_gate(ws,s,a.gate,a.actor,a.reason))
    elif cmd=='reopen-task': print(a.task,'done -> pending | dependientes en riesgo:',reopen_task(ws,s,a.task,a.actor,a.reason) or '-')
    elif cmd=='accept-risk': accept_risk(s,a.gate,a.actor,a.reason); print(a.gate,'riesgo aceptado')
    elif cmd=='approve':
        approve(op,s,a.gate,a.actor,a.evidence); s['gates'][a.gate]['artifacts']=okf_promote(ws,_gate_files(s,design,a.gate)); s['gates'][a.gate].pop('at_risk',None)
        print('artefactos stable:',len(s['gates'][a.gate]['artifacts']))
    elif cmd=='start': start(s,a.task)
    else: complete(s,design,a.task,a.evidence)
    persist(op,s); print('OK')
if __name__=='__main__': main()
