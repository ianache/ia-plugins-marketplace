import argparse,json,pathlib,sys,datetime
SKILLS=['dm-schema-reconstruction-analyzer','dm-data-boundary-designer','dm-logical-model-designer','dm-physical-model-designer','dm-database-migration-designer','dm-data-design-validator']
# (skill index, completion gate number). El número de gate es fijo por skill: G1 As-Is, G2 ownership, G3 lógico, G4 físico, G5 migración, G6 validación.
# Cada escenario usa solo los que aplican; una tarea entra por el gate de cierre de la anterior (G0 la primera), nunca por su propio gate.
STEPS={'greenfield':[(2,2),(3,3),(4,4),(5,5),(6,6)],'brownfield':[(1,1),(2,2),(6,6)],'evolution':[(1,1),(2,2),(3,3),(4,4),(5,5),(6,6)]}
SCHEMA='2'  # versión del formato de la corrida; una corrida con otra versión se rechaza
STATES={'PENDING','IN_PROGRESS','NEEDS_REVIEW','DONE','BLOCKED','FAILED'}
TRANS={'PENDING':{'IN_PROGRESS','BLOCKED'},'IN_PROGRESS':{'NEEDS_REVIEW','FAILED','BLOCKED'},'NEEDS_REVIEW':{'DONE','FAILED','BLOCKED'},'FAILED':{'IN_PROGRESS'},'BLOCKED':{'IN_PROGRESS'},'DONE':set()}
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

_PM=json.loads((pathlib.Path(__file__).resolve().parents[1]/'assets'/'pathmap.json').read_text(encoding='utf-8'))
def _now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def _gate_files(plan,d,gate):
 """Entregables del gate: archivos de `output_files` cuyo último gate productor es este (un archivo que varias skills
 amplían se promueve solo al cerrar el último de sus gates; antes sigue en draft)."""
 cg={t['skill']:t['completion_gate'] for t in plan['tasks']};out=[]
 for rel,s in _PM['output_files'].items():
  gs=[cg[x] for x in ([s] if isinstance(s,str) else s) if x in cg]
  if gs and max(gs,key=lambda g:int(g[1:]))==gate:out.append((d/rel,None))
 return okf_collect(out)
def _order(gates):return sorted(gates,key=lambda g:int(g[1:]))
def _produced(plan,d,gate):
 sk={t['skill'] for t in plan['tasks'] if t['completion_gate']==gate}
 return okf_collect([(d/rel,None) for rel,s in _PM['output_files'].items() if sk&set([s] if isinstance(s,str) else s)],None,None)
def _reopen(w,gates,gate,actor,reason,plan,d):
 """Anula la aprobación del gate: sus artefactos vuelven a draft y los gates posteriores aprobados quedan en riesgo."""
 g=gates[gate];prev={k:g.get(k) for k in ('actor','evidence','at')};o=_order(gates)
 demoted=okf_demote(w,g.get('artifacts'))+okf_demote_overlap(w,_produced(plan,d,gate),[x for k,x in gates.items() if o.index(k)>o.index(gate) and x.get('approved')])
 gates[gate]={'approved':False,'actor':None,'evidence':None,'artifacts':[],'reopened':{'by':actor,'at':_now(),'reason':reason,'demoted':demoted,'previous':prev}}
 o=_order(gates)
 for k,x in gates.items():
  if o.index(k)>o.index(gate) and x.get('approved'):x['at_risk']={'since':_now(),'because':gate,'reason':reason}
 return demoted
def _sweep(r,w,gates,plan,d):
 """Un artefacto aprobado que se editó después de la aprobación invalida el gate que lo aprobó."""
 chg=False
 for k,g in list(gates.items()):
  if g.get('approved') and g.get('artifacts'):
   dr=okf_drift(w,g['artifacts'])
   if dr:
    _reopen(w,gates,k,'process:okf-drift','edición posterior a la aprobación: '+', '.join(dr),plan,d);chg=True
    print('AVISO: %s reabierto por edición posterior a la aprobación: %s'%(k,', '.join(dr)),file=sys.stderr)
 if chg:save(r/'gate-register.json',gates)
def paths(a):
 w=pathlib.Path(a.workspace).resolve();pm=json.loads((pathlib.Path(__file__).resolve().parents[1]/'assets'/'pathmap.json').read_text(encoding='utf-8'));return w/pm['orchestrator_root'].strip('/')/a.run_id,w/pm['deliverable_root'].format(run_id=a.run_id).strip('/')
def load(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('command',choices=['init','check','status','approve-gate','transition','complete','reopen-gate','reopen-task','accept-risk']);ap.add_argument('--workspace',default='.');ap.add_argument('--run-id',required=True);ap.add_argument('--scenario',choices=list(STEPS));ap.add_argument('--gate');ap.add_argument('--actor');ap.add_argument('--evidence');ap.add_argument('--task');ap.add_argument('--to');ap.add_argument('--reason');a=ap.parse_args();r,d=paths(a)
 if a.command=='init':
  if r.exists():raise ValueError('run ya existe: no sobrescribir')
  if not a.scenario:raise ValueError('scenario requerido')
  r.mkdir(parents=True);d.mkdir(parents=True,exist_ok=True)
  tasks=[]
  for i,(si,g) in enumerate(STEPS[a.scenario],1):
   tasks.append({'id':f'T{i:02d}','skill':SKILLS[si-1],'depends_on':[f'T{i-1:02d}'] if i>1 else [],'state':'PENDING','entry_gate':'G0' if i==1 else f'G{STEPS[a.scenario][i-2][1]}','completion_gate':f'G{g}','evidence':[]})
  save(r/'execution-plan.json',{'schema_version':SCHEMA,'scenario':a.scenario,'tasks':tasks,'design_root':str(d),'history':[]})
  save(r/'gate-register.json',{'G0':{'approved':False,'actor':None,'evidence':None},**{f'G{g}':{'approved':False,'actor':None,'evidence':None} for _,g in STEPS[a.scenario]}})
  save(r/'scope-manifest.json',{'scenario':a.scenario,'sources':[],'adr_refs':[],'service_ids':[],'bounded_context_ids':[],'schema_ids':[]})
  print('INITIALIZED',r,d);return
 if not r.exists():raise ValueError('run no existe')
 plan=load(r/'execution-plan.json');gates=load(r/'gate-register.json');scope=load(r/'scope-manifest.json');tasks=plan['tasks'];w=pathlib.Path(a.workspace).resolve();_sweep(r,w,gates,plan,d)
 if plan.get('schema_version')!=SCHEMA:raise ValueError(f"corrida con schema_version {plan.get('schema_version')!r}; este CLI usa {SCHEMA!r}. Crear una corrida nueva con init")
 if a.command=='check':
  assert all(t['skill'] in SKILLS for t in tasks)
  assert all(t['state'] in STATES for t in tasks), 'estado de tarea invalido'
  seen=set()
  for t in tasks:
   assert all(dep in seen for dep in t['depends_on']), 'DAG invalido'
   assert t['entry_gate'] in gates and t['completion_gate'] in gates
   seen.add(t['id'])
  print('CHECK OK',len(tasks),'tasks','| gates en riesgo:',[k for k,g in gates.items() if g.get('at_risk')] or '-');return
 if a.command=='status':
  print(json.dumps({'scenario':plan['scenario'],'tasks':tasks,'gates':gates},ensure_ascii=False,indent=2));return
 if a.command in ('transition','complete'):
  to='DONE' if a.command=='complete' else a.to
  t=next((x for x in tasks if x['id']==a.task),None)
  if not t:raise ValueError('tarea desconocida')
  if to not in STATES:raise ValueError('estado destino requerido: '+', '.join(sorted(STATES)))
  if to not in TRANS[t['state']]:raise ValueError(f"transicion no permitida: {t['state']} -> {to}")
  if not a.actor:raise ValueError('actor requerido')
  reason=a.reason or ('revision completada' if to=='DONE' else None)
  if not reason:raise ValueError('motivo (--reason) requerido')
  if to=='IN_PROGRESS':
   if not gates[t['entry_gate']]['approved']:raise ValueError('gate de entrada no aprobado')
   if any(next(x for x in tasks if x['id']==dep)['state']!='DONE' for dep in t['depends_on']):raise ValueError('dependencias incompletas')
  ev=None
  if to in ('NEEDS_REVIEW','DONE'):
   if not a.evidence or not pathlib.Path(a.evidence).exists():raise ValueError('evidencia debe existir')
   ev=str(pathlib.Path(a.evidence).resolve());t['evidence'].append(ev)
  old=t['state'];t['state']=to
  if to in ('IN_PROGRESS','DONE'):t.pop('at_risk',None)
  plan.setdefault('history',[]).append({'task':t['id'],'from':old,'to':to,'actor':a.actor,'reason':reason,'evidence':ev,'at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
  save(r/'execution-plan.json',plan);print(t['id'],old,'->',to);return
 if a.command in ('reopen-gate','reopen-task','accept-risk'):
   if not a.actor or not a.actor.startswith('human:') or not a.reason:raise ValueError('actor humano (human:<nombre>) y motivo requeridos')
   if a.command=='reopen-task':
    t=next((x for x in tasks if x['id']==a.task),None)
    if not t:raise ValueError('tarea desconocida')
    if t['state']!='DONE':raise ValueError('solo se reabre una tarea DONE: '+t['state'])
    t['state']='PENDING';plan.setdefault('history',[]).append({'task':t['id'],'from':'DONE','to':'PENDING','actor':a.actor,'reason':a.reason,'evidence':None,'at':_now()})
    dep,todo=set(),[t['id']]
    while todo:
     x=todo.pop()
     for y in tasks:
      if x in y['depends_on'] and y['id'] not in dep:dep.add(y['id']);todo.append(y['id'])
    for y in tasks:
     if y['id'] in dep and y['state']=='DONE':y['at_risk']={'since':_now(),'because':t['id'],'reason':a.reason}
    if gates[t['completion_gate']]['approved']:_reopen(w,gates,t['completion_gate'],a.actor,'tarea %s reabierta: %s'%(t['id'],a.reason),plan,d);save(r/'gate-register.json',gates)
    save(r/'execution-plan.json',plan);print(t['id'],'DONE -> PENDING | dependientes en riesgo:',sorted(dep) or '-');return
   if a.gate not in gates:raise ValueError('gate desconocido')
   if a.command=='reopen-gate':
    if not gates[a.gate]['approved']:raise ValueError('solo se reabre un gate aprobado')
    n=len(_reopen(w,gates,a.gate,a.actor,a.reason,plan,d));save(r/'gate-register.json',gates);print(a.gate,'reabierto; artefactos devueltos a draft:',n);return
   if not gates[a.gate].get('at_risk'):raise ValueError('el gate no está en riesgo')
   gates[a.gate]['risk_accepted']={'by':a.actor,'at':_now(),'reason':a.reason,'because':gates[a.gate]['at_risk']['because']};gates[a.gate].pop('at_risk');save(r/'gate-register.json',gates);print(a.gate,'riesgo aceptado');return
 if a.command=='approve-gate':
  if a.gate not in gates:raise ValueError('gate desconocido')
  if not a.actor or not a.actor.startswith('human:') or not a.evidence:raise ValueError('actor humano y evidencia requeridos')
  if a.gate=='G0':
   if not scope['sources'] or not scope['adr_refs']:raise ValueError('G0 requiere fuentes y ADR')
  else:
   order=sorted(gates,key=lambda g:int(g[1:]));prior=order[order.index(a.gate)-1]
   if not gates[prior]['approved']:raise ValueError('gate previo pendiente')
   required=[t for t in tasks if t['completion_gate']==a.gate]
   if not required or any(t['state']!='DONE' for t in required):raise ValueError('tareas del gate incompletas')
  gates[a.gate]={'approved':True,'actor':a.actor,'evidence':a.evidence,'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'artifacts':okf_promote(w,_gate_files(plan,d,a.gate))};save(r/'gate-register.json',gates);print('APPROVED',a.gate,'| artefactos stable:',len(gates[a.gate]['artifacts']))
if __name__=='__main__':
 try:main()
 except (ValueError,AssertionError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
