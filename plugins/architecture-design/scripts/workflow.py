#!/usr/bin/env python3
"""Human-controlled workflow for architecture-design. Plans per scenario, persists task/gate state and
enforces ordering. It never executes skills and never approves a gate on its own behalf."""
import argparse,datetime,json,sys
from pathlib import Path

PREFIX='architecture-'
GATE_OF={'context-and-evidence-designer':'G1','asr-and-solution-designer':'G2','decision-governor':'G3',
         'conformance-assessor':'G4','evolution-governor':'G5','development-handoff':'G6'}
OPTIONAL={'conformance-assessor','evolution-governor'}
SCENARIOS={
 'greenfield':['context-and-evidence-designer','asr-and-solution-designer','decision-governor','development-handoff'],
 'brownfield':['context-and-evidence-designer','asr-and-solution-designer','decision-governor','conformance-assessor','development-handoff'],
 'evolution':['context-and-evidence-designer','asr-and-solution-designer','decision-governor','conformance-assessor','evolution-governor','development-handoff'],
}
ALIASES={'continuous-governance':'evolution'}  # continuous governance reuses the evolution chain
GATES=['G0','G1','G2','G3','G4','G5','G6']
STATES={'PENDING','READY','IN_PROGRESS','NEEDS_REVIEW','DONE','BLOCKED','FAILED'}
TRANS={'PENDING':{'READY','BLOCKED'},'READY':{'IN_PROGRESS','BLOCKED'},'IN_PROGRESS':{'NEEDS_REVIEW','FAILED','BLOCKED'},
       'NEEDS_REVIEW':{'DONE','FAILED','BLOCKED'},'FAILED':{'READY'},'BLOCKED':{'READY'},'DONE':set()}
MANIFEST_KEYS=('producer','inputs','outputs','sources','open_questions','gate','status')
ROUTES={k:'./'+v for k,v in json.loads((Path(__file__).resolve().parents[1]/'assets'/'pathmap.json').read_text(encoding='utf-8'))['document_types'].items()}  # fuente unica: assets/pathmap.json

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

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def fail(m):raise ValueError(m)
ORCH_ROOT=json.loads((Path(__file__).resolve().parents[1]/'assets'/'pathmap.json').read_text(encoding='utf-8'))['orchestrator_root'].strip('/')  # campo orchestrator_root de pathmap.json
def run_path(root,run):return Path(root)/ORCH_ROOT/run

def build_plan(scenario):
    names=SCENARIOS[scenario]
    gates=['G0']+[GATE_OF[n] for n in names]
    tasks=[]
    for i,n in enumerate(names):
        g=GATE_OF[n]
        tasks.append({'id':f'T{i+1:02d}','skill':PREFIX+n,'depends_on':[f'T{i:02d}'] if i else [],
                      'entry_gate':gates[i],'gate':g,'optional':n in OPTIONAL})
    omissions=[{'gate':GATE_OF[n],'skill':PREFIX+n,'justification':None} for n in GATE_OF if n in OPTIONAL and n not in names]
    return tasks,gates,omissions

def init(root,run,scenario):
    scenario=ALIASES.get(scenario,scenario)
    if scenario not in SCENARIOS:fail('unknown scenario: '+str(scenario))
    out=run_path(root,run);out.mkdir(parents=True,exist_ok=False)
    design=Path(root)/'architecture';design.mkdir(parents=True,exist_ok=True)
    (design/'adrs').mkdir(exist_ok=True);(design/'asrs').mkdir(exist_ok=True)
    tasks,gates,omissions=build_plan(scenario)
    state={'run_id':run,'scenario':scenario,'created_at':now(),'design_path':str(design),
           'pathmap':'assets/pathmap.md','pathmap_status':'v1.2.0_proposed_conventions',
           'gates':{g:{'status':'pending_human_approval','approver':None,'decided_at':None,'evidence':None} for g in gates},
           'tasks':[{'id':t['id'],'skill':t['skill'],'status':'PENDING','attempt':0,'history':[]} for t in tasks],
           'omissions':omissions}
    save(out/'execution-plan.json',{'run_id':run,'scenario':scenario,'tasks':tasks,'omissions':omissions,
                                    'gate_policy':'human approval required; no autoapproval'})
    save(out/'state.json',state)
    save(out/'scope-manifest.json',{'scenario':scenario,'sources':[],'adr_refs':[],
                                    'missing_sources':['Add approved sources before G0 approval']})
    save(out/'routing-contracts.json',{'pathmap_version':'1.2.0','document_type_paths':ROUTES,
        'policy':'orchestrator must supply per-artifact routing; block unknown types; explicit user override only'})
    return out

def check(r):
    plan=load(r/'execution-plan.json');state=load(r/'state.json')
    if plan['scenario'] not in SCENARIOS:fail('unknown scenario')
    ids=[t['id'] for t in plan['tasks']]
    if not ids or len(ids)!=len(set(ids)):fail('duplicate/empty task IDs')
    if [t['id'] for t in state['tasks']]!=ids:fail('state tasks mismatch')
    seen=set()
    for t in plan['tasks']:
        if not t['skill'].startswith(PREFIX) or t['skill'][len(PREFIX):] not in GATE_OF:fail('unknown skill: '+t['skill'])
        if t['gate']!=GATE_OF[t['skill'][len(PREFIX):]]:fail('gate does not match skill: '+t['id'])
        if t['entry_gate'] not in state['gates'] or t['gate'] not in state['gates']:fail('unknown gate in '+t['id'])
        if GATES.index(t['entry_gate'])>=GATES.index(t['gate']):
            fail(f"gate cycle: {t['id']} enters on {t['entry_gate']} but completes {t['gate']}")
        for d in t['depends_on']:
            if d not in seen:fail('invalid DAG at '+t['id'])
        seen.add(t['id'])
    if any(s['status'] not in STATES for s in state['tasks']):fail('invalid task status')
    if any(g['status'] not in ('pending_human_approval','approved') for g in state['gates'].values()):fail('invalid gate status')
    if any(g['status']=='approved' and not all(g.get(k) for k in ('approver','decided_at','evidence')) for g in state['gates'].values()):
        fail('unsubstantiated gate approval')
    _sweep(r,plan,state)
    return plan,state

def _task(plan,state,tid):
    t=next((x for x in plan['tasks'] if x['id']==tid),None)
    if not t:fail('unknown task')
    return t,next(x for x in state['tasks'] if x['id']==tid)

def _check_manifest(path,task):
    if not path or not Path(path).is_file():fail('output manifest required and must exist')
    m=load(path)
    if not isinstance(m,dict) or any(k not in m for k in MANIFEST_KEYS):fail('manifest missing keys')
    if m['producer']!=task['skill']:fail('manifest producer does not match task skill')
    if m['gate']!=task['gate']:fail('manifest gate does not match task gate')

def transition(r,tid,to,actor,reason,manifest=None):
    plan,state=check(r);task,entry=_task(plan,state,tid);old=entry['status']
    if to not in STATES:fail('unknown state')
    if to not in TRANS[old]:fail(f'forbidden transition {old} -> {to}')
    if not actor or not reason:fail('actor and reason required')
    by={s['id']:s for s in state['tasks']}
    if to in ('READY','IN_PROGRESS'):
        if any(by[d]['status']!='DONE' for d in task['depends_on']):fail('dependencies not DONE')
        if state['gates'][task['entry_gate']]['status']!='approved':fail('task entry gate not approved')
    if to in ('NEEDS_REVIEW','DONE'):_check_manifest(manifest,task)
    if to=='IN_PROGRESS':entry['attempt']+=1
    if to in ('IN_PROGRESS','DONE'):entry.pop('at_risk',None)
    entry['status']=to
    entry['history'].append({'from':old,'to':to,'at':now(),'actor':actor,'reason':reason,'manifest':str(manifest) if manifest else None})
    save(r/'state.json',state);return old,to

def approve_gate(r,gate,actor,evidence):
    plan,state=check(r)
    if gate not in state['gates']:fail('unknown gate (not part of this scenario)')
    g=state['gates'][gate]
    if g['status']=='approved':fail('already approved')
    if not actor or not actor.startswith('human:') or not evidence:fail('human actor (human:<name>) and evidence required')
    active=list(state['gates'])
    if gate=='G0':
        m=load(r/'scope-manifest.json')
        if not m.get('sources') or m.get('missing_sources'):fail('scope sources incomplete')
    else:
        prev=active[active.index(gate)-1]
        if state['gates'][prev]['status']!='approved':fail(f'previous gate {prev} pending')
        by={s['id']:s for s in state['tasks']}
        required=[t['id'] for t in plan['tasks'] if t['gate']==gate]
        if any(by[t]['status']!='DONE' for t in required):fail('tasks of the gate not DONE')
        if gate=='G6' and any(not o.get('justification') for o in state['omissions']):
            fail('omitted conditional gates need a justification')
    ws,fl=_gate_files(plan,state,gate)
    g.update(status='approved',approver=actor,decided_at=now(),evidence=evidence,artifacts=okf_promote(ws,fl));g.pop('at_risk',None)
    save(r/'state.json',state);return len(g['artifacts'])

def _ws(state):return Path(state['design_path']).parent
def _outs(state,t):
    ws=_ws(state);by={s['id']:s for s in state['tasks']}
    ms=[h['manifest'] for h in by[t['id']]['history'] if h.get('manifest')]
    if not ms or not Path(ms[-1]).is_file():return
    for o in load(ms[-1]).get('outputs') or []:
        o=o.get('path') if isinstance(o,dict) else o
        if not isinstance(o,str):continue
        for c in (Path(o),ws/o):
            if c.is_file():yield c.resolve();break
def _gate_files(plan,state,gate):
    """Archivos OKF que declaran, en el último manifiesto de cada tarea del gate, sus `outputs`."""
    ws=_ws(state);mine,later=[],set()
    for t in plan['tasks']:
        if t['gate']==gate:mine+=list(_outs(state,t))
        elif GATES.index(t['gate'])>GATES.index(gate):later.update(_outs(state,t))  # lo que un gate posterior vuelve a producir se promueve allí
    return ws,okf_collect([(f,None) for f in mine if f not in later])
def _produced(plan,state,gate): return okf_collect([(f,None) for t in plan['tasks'] if t['gate']==gate for f in _outs(state,t)],None,None)
def _reopen(plan,state,gate,actor,reason):
    """Anula la aprobación del gate: sus artefactos vuelven a draft y los gates posteriores aprobados quedan en riesgo."""
    g=state['gates'][gate];prev={k:g.get(k) for k in ('approver','decided_at','evidence')}
    order=list(state['gates']);demoted=okf_demote(_ws(state),g.get('artifacts'))+okf_demote_overlap(_ws(state),_produced(plan,state,gate),[x for k,x in state['gates'].items() if order.index(k)>order.index(gate) and x['status']=='approved'])
    g.update(status='pending_human_approval',approver=None,decided_at=None,evidence=None,artifacts=[]);g.pop('at_risk',None)
    g['reopened']={'by':actor,'at':now(),'reason':reason,'demoted':demoted,'previous':prev}
    order=list(state['gates'])
    for k,x in state['gates'].items():
        if order.index(k)>order.index(gate) and x['status']=='approved':x['at_risk']={'since':now(),'because':gate,'reason':reason}
    return demoted
def _sweep(r,plan,state):
    """Un artefacto aprobado que se editó después de la aprobación invalida el gate que lo aprobó."""
    chg=False
    for k,g in state['gates'].items():
        if g['status']=='approved' and g.get('artifacts'):
            d=okf_drift(_ws(state),g['artifacts'])
            if d:
                _reopen(plan,state,k,'process:okf-drift','edición posterior a la aprobación: '+', '.join(d));chg=True
                print(f"AVISO: {k} reabierto por edición posterior a la aprobación: "+', '.join(d),file=sys.stderr)
    if chg:save(r/'state.json',state)
def _human(actor):
    if not actor or not actor.startswith('human:'):fail('la decisión debe ser human:<nombre>')
def reopen_gate(r,gate,actor,reason):
    plan,state=check(r);_human(actor)
    if gate not in state['gates']:fail('unknown gate')
    if state['gates'][gate]['status']!='approved':fail('solo se reabre un gate approved')
    d=_reopen(plan,state,gate,actor,reason);save(r/'state.json',state);return len(d)
def reopen_task(r,tid,actor,reason):
    plan,state=check(r);_human(actor);task,entry=_task(plan,state,tid)
    if entry['status']!='DONE':fail('solo se reabre una tarea DONE: '+entry['status'])
    new='READY' if state['gates'][task['entry_gate']]['status']=='approved' else 'PENDING'
    entry['status']=new;entry['history'].append({'from':'DONE','to':new,'at':now(),'actor':actor,'reason':reason,'manifest':None})
    dep,todo=set(),[tid]
    while todo:
        x=todo.pop()
        for t in plan['tasks']:
            if x in t['depends_on'] and t['id'] not in dep:dep.add(t['id']);todo.append(t['id'])
    for s in state['tasks']:
        if s['id'] in dep and s['status']=='DONE':s['at_risk']={'since':now(),'because':tid,'reason':reason}
    if state['gates'][task['gate']]['status']=='approved':_reopen(plan,state,task['gate'],actor,f'tarea {tid} reabierta: {reason}')
    save(r/'state.json',state);return new,sorted(dep)
def accept_risk(r,gate,actor,reason):
    plan,state=check(r);_human(actor);g=state['gates'].get(gate)
    if not g or not g.get('at_risk'):fail('el gate no está en riesgo')
    g['risk_accepted']={'by':actor,'at':now(),'reason':reason,'because':g['at_risk']['because']};g.pop('at_risk');save(r/'state.json',state)

def justify_omission(r,gate,text):
    plan,state=check(r)
    o=next((x for x in state['omissions'] if x['gate']==gate),None)
    if not o:fail('gate is not an omitted conditional gate')
    if not text or not text.strip():fail('justification required')
    o['justification']=text.strip();save(r/'state.json',state)

def status(r):
    plan,state=check(r)
    done=sum(s['status']=='DONE' for s in state['tasks'])
    return {'scenario':state['scenario'],'progress':f"{done}/{len(state['tasks'])}",
            'tasks':{s['id']:s['status'] for s in state['tasks']},
            'gates':{g:v['status'] for g,v in state['gates'].items()},
            'omissions':[{'gate':o['gate'],'justified':bool(o['justification'])} for o in state['omissions']],
            'gates_at_risk':[g for g,v in state['gates'].items() if v.get('at_risk')],
            'tasks_at_risk':[s['id'] for s in state['tasks'] if s.get('at_risk')]}

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('init');a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--run-id',required=True)
    a.add_argument('--scenario',choices=sorted(list(SCENARIOS)+list(ALIASES)),required=True)
    for n in ('check','status'):
        a=sub.add_parser(n);a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--run-id',required=True)
    a=sub.add_parser('transition');a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--run-id',required=True)
    a.add_argument('--task',required=True);a.add_argument('--to',required=True,choices=sorted(STATES));a.add_argument('--actor',required=True)
    a.add_argument('--reason',required=True);a.add_argument('--manifest',type=Path)
    a=sub.add_parser('approve-gate');a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--run-id',required=True)
    a.add_argument('--gate',required=True);a.add_argument('--actor',required=True);a.add_argument('--evidence',required=True)
    a=sub.add_parser('justify-omission');a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--run-id',required=True)
    a.add_argument('--gate',required=True);a.add_argument('--text',required=True)
    for nm,extra in (('reopen-gate','--gate'),('reopen-task','--task'),('accept-risk','--gate')):
        a=sub.add_parser(nm);a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--run-id',required=True)
        a.add_argument(extra,required=True);a.add_argument('--actor',required=True);a.add_argument('--reason',required=True)
    x=ap.parse_args(argv)
    try:
        if x.cmd=='init':print(init(x.root,x.run_id,x.scenario));return 0
        r=run_path(x.root,x.run_id)
        if not r.exists():fail('run does not exist')
        if x.cmd=='check':check(r);print('plan, state and gates structurally valid')
        elif x.cmd=='status':print(json.dumps(status(r),ensure_ascii=False,indent=2))
        elif x.cmd=='transition':o,n=transition(r,x.task,x.to,x.actor,x.reason,x.manifest);print(x.task,o,'->',n)
        elif x.cmd=='approve-gate':k=approve_gate(r,x.gate,x.actor,x.evidence);print(x.gate,'APPROVED (recorded claim; identity not verified); stable artifacts: %d'%k)
        elif x.cmd=='reopen-gate':print(x.gate,'reabierto; artefactos devueltos a draft:',reopen_gate(r,x.gate,x.actor,x.reason))
        elif x.cmd=='reopen-task':nw,dp=reopen_task(r,x.task,x.actor,x.reason);print(x.task,'DONE ->',nw,'| dependientes en riesgo:',dp or '-')
        elif x.cmd=='accept-risk':accept_risk(r,x.gate,x.actor,x.reason);print(x.gate,'riesgo aceptado')
        else:justify_omission(r,x.gate,x.text);print('omission of',x.gate,'justified')
    except (ValueError,FileNotFoundError,KeyError,json.JSONDecodeError) as e:
        print('ERROR:',e,file=sys.stderr);return 2
    return 0
if __name__=='__main__':sys.exit(main())
