#!/usr/bin/env python3
"""Visor web de solo lectura de los runs de todos los plugins de un workspace.

Busca `<workspace>/.iap_kbm/<plugin>/runs/<run-id>/` y sirve un panel HTML más una API JSON.
Lee los runs STD-RUN-001 (`run.yaml`, `plan.yaml`, `ledger.yaml`, `gates.yaml`) y, en modo lectura, los runs
anteriores (familias A, B y D) con los lectores de `run_core.LEGACY`. No escribe en ningún run.
Las acciones se ejecutan con el `workflow.py` de cada plugin. Requiere PyYAML.

Uso: python server.py --workspace <ruta> [--host 127.0.0.1] [--port 8765]
"""
import argparse, datetime, getpass, hashlib, http.server, json, os, pathlib, re, secrets, shutil, subprocess, sys, threading
from urllib.parse import parse_qs, unquote, urlsplit

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'iap_kbm_core'))  # paquete iap-kbm-core (fuente común)
from iap_kbm_core import run_core  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kb  # noqa: E402
import terminal  # noqa: E402

# Recursos junto al módulo; con PyInstaller (onefile) están en la carpeta temporal _MEIPASS.
FROZEN = bool(getattr(sys, 'frozen', False))
RES_DIR = pathlib.Path(getattr(sys, '_MEIPASS', pathlib.Path(__file__).resolve().parent))
PAGE = RES_DIR / 'index.html'
KB_PAGE = RES_DIR / 'kb.html'
# Raíz con plugins/<plugin>/skills/*/scripts/workflow.py para las acciones de escritura. Desde código: el repo que contiene el visor;
# empaquetado: la carpeta actual o --repo.
REPO_ROOT = pathlib.Path.cwd() if FROZEN else pathlib.Path(__file__).resolve().parents[3]
GATE_OK = ('APPROVED', 'OMITTED')
# Preguntas al CLI de Claude: solo lectura. Sin shell, sin escritura y sin red.
ASK_TOOLS = ['Read', 'Grep', 'Glob']
ASK_DISALLOWED = ['Bash', 'Edit', 'Write', 'NotebookEdit', 'WebFetch', 'WebSearch', 'Task']
ASK_MAX_CHARS = 2000
ASK_TIMEOUT_S = 180
ASK_LOCK = threading.Lock()  # una pregunta a la vez
ACTION_LOCK = threading.Lock()  # una acción de escritura a la vez
# Token de la terminal integrada: nuevo en cada arranque, solo lo recibe la página servida desde localhost.
TERM_TOKEN = secrets.token_urlsafe(24)
LOCAL_ADDRS = ('127.0.0.1', '::1')
# Acciones de escritura (botones play): solo llaman a workflow.py con argumentos validados. Sin shell.
ACTION_TIMEOUT_S = 120
ACTION_CMDS = {'start': 'start', 'review': 'review', 'complete': 'complete', 'approve-gate': 'approve-gate', 'cancel': 'update', 'attach': 'attach-session'}
TASK_RE = re.compile(r'^T\d{1,3}$')
GATE_RE = re.compile(r'^G\d{1,3}$')
ACTOR_RE = re.compile(r'^(human|team|process):[\w.@-]{1,64}$')


def _yaml(p):
    p = pathlib.Path(p)
    if not p.is_file(): return {}
    return yaml.safe_load(p.read_text(encoding='utf-8')) or {}


def _events(p):
    p = pathlib.Path(p)
    if not p.is_file(): return []
    out = []
    for line in p.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line: continue
        try: out.append(json.loads(line))
        except json.JSONDecodeError: out.append({'raw': line})
    return out


def _when(value):
    """Instante de una marca ISO 8601 con zona, o None si falta o no es válida."""
    try: return datetime.datetime.fromisoformat(str(value).replace('Z', '+00:00')).timestamp()
    except (TypeError, ValueError): return None


def _legacy_kind(rd):
    """Familia del run anterior, o None si el directorio no es un run legacy reconocible."""
    rd = pathlib.Path(rd)
    if (rd / 'run.yaml').is_file(): return None
    if (rd / 'execution-plan.yaml').is_file() and (rd / 'task-ledger.yaml').is_file(): return 'family-b'
    if (rd / 'execution-plan.json').is_file() and (rd / 'task-ledger.json').is_file(): return 'family-a'
    if (rd / 'execution-plan.json').is_file() and (rd / 'run-manifest.json').is_file(): return 'family-d'
    return None


def _kb_rel(rel, run_dir, ws):
    """Ruta relativa al workspace si la referencia es un .md visible dentro del workspace (abrible en /kb); si no, None."""
    rel = str(rel or '').replace('\\', '/')
    if not rel.lower().endswith('.md') or '\x00' in rel: return None
    root = pathlib.Path(ws).resolve()
    for base in (pathlib.Path(run_dir), pathlib.Path(ws)):
        c = base / rel
        if c.is_file():
            try: out = c.resolve().relative_to(root)
            except (ValueError, OSError): return None
            return None if not _visible_parts(out.parts) else out.as_posix()
    return None


def _visible_parts(parts):
    """Las rutas ocultas solo son accesibles en `.iap_kbm/` (estado de los runs), y solo en lectura."""
    return bool(parts) and not any(p in ('', '.', '..') for p in parts) and all(not p.startswith('.') or (i == 0 and p == '.iap_kbm') for i, p in enumerate(parts))


def _decision(d, rd, ws):
    """La decisión humana con la ruta de su evidencia y el enlace al visor (si lo tiene)."""
    if not isinstance(d, dict): return d
    ev = d.get('evidence')
    p = str((ev.get('path') if isinstance(ev, dict) else ev) or '')
    return {**d, 'evidence_path': p or None, 'evidence_kb': _kb_rel(p, rd, ws) if p else None}


def _proposal(pr, rd, ws):
    """La propuesta del gate con sus evidencias como {path, kb}."""
    if not isinstance(pr, dict): return pr
    refs = []
    for r in pr.get('evidence_refs') or []:
        p = str((r.get('path') if isinstance(r, dict) else r) or '')
        refs.append({'path': p, 'kb': _kb_rel(p, rd, ws)})
    return {**pr, 'refs': refs}


def _verify(ref, run_dir, ws):
    """Comprueba una referencia {path, sha256}. Busca primero en el run y luego en el workspace."""
    rel = str(ref.get('path') or '')
    found = next((c for c in (pathlib.Path(run_dir) / rel, pathlib.Path(ws) / rel) if rel and c.is_file()), None)
    if found is None: state = 'missing'
    elif not ref.get('sha256'): state = 'unhashed'
    else:
        digest = hashlib.sha256(found.read_bytes()).hexdigest()
        state = 'ok' if digest == ref['sha256'] else 'mismatch'
    return dict(ref, path=rel, state=state)


SESSION_RE = re.compile(r'^[0-9a-fA-F-]{8,64}$')
LOG_TAIL_BYTES = 2 * 1024 * 1024  # solo el final de la transcripción
LOG_MAX_ITEMS = 80
LOG_CHARS = 500


def session_file(sid):
    """Transcripción local de Claude Code de una sesión (~/.claude/projects/*/<sid>.jsonl); None si no existe."""
    if not sid or not SESSION_RE.match(sid): return None
    return next(pathlib.Path.home().joinpath('.claude', 'projects').glob('*/%s.jsonl' % sid), None)


def recent_sessions(limit=15):
    """Sesiones de Claude Code más recientes (transcripciones locales) para elegir cuál vincular a una tarea."""
    files = sorted(pathlib.Path.home().joinpath('.claude', 'projects').glob('*/*.jsonl'), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    out = []
    for f in files:
        if not SESSION_RE.match(f.stem): continue
        cwd, preview = '', ''
        try:
            with f.open('r', encoding='utf-8', errors='replace') as fh:
                for i, line in enumerate(fh):
                    if i > 60 or (cwd and preview): break
                    try: e = json.loads(line)
                    except ValueError: continue
                    cwd = cwd or e.get('cwd') or ''
                    if not preview and e.get('type') == 'user':
                        txt = _blocks((e.get('message') or {}).get('content'))
                        preview = next((v for k, v in txt if k == 'text' and v), '')[:90]
        except OSError: continue
        out.append({'session': f.stem, 'cwd': cwd, 'modified': int(f.stat().st_mtime), 'preview': preview})
    return out


def _session_activity(status, sid):
    """Para una tarea IN_PROGRESS con sesión: última escritura de su transcripción (epoch), o None si no hay transcripción."""
    if status != 'IN_PROGRESS' or not sid: return None
    f = session_file(sid)
    return int(f.stat().st_mtime) if f else None


def _blocks(content):
    """Bloques visibles de un mensaje: texto, herramientas y resultados. El razonamiento interno (thinking) se omite."""
    if isinstance(content, str): return [('text', content)]
    out = []
    for b in content if isinstance(content, list) else []:
        if not isinstance(b, dict): continue
        kind = b.get('type')
        if kind == 'text': out.append(('text', b.get('text', '')))
        elif kind == 'tool_use': out.append(('tool', '%s %s' % (b.get('name', ''), json.dumps(b.get('input', {}), ensure_ascii=False))))
        elif kind == 'tool_result':
            c = b.get('content')
            text = c if isinstance(c, str) else ' '.join(x.get('text', '') for x in c if isinstance(x, dict)) if isinstance(c, list) else ''
            out.append(('result', text))
    return out


def session_log(sid):
    """Últimos mensajes de la sesión que ejecuta una tarea. Devuelve (respuesta, código HTTP)."""
    f = session_file(sid)
    if f is None: return {'error': 'transcripción de la sesión no encontrada'}, 404
    size = f.stat().st_size
    with f.open('rb') as fh:
        if size > LOG_TAIL_BYTES:
            fh.seek(size - LOG_TAIL_BYTES); fh.readline()
        lines = fh.read().decode('utf-8', errors='replace').splitlines()
    items = []
    for line in lines:
        try: d = json.loads(line)
        except ValueError: continue
        if d.get('type') not in ('user', 'assistant'): continue
        for kind, text in _blocks((d.get('message') or {}).get('content')):
            text = str(text or '').strip()
            if text: items.append({'at': d.get('timestamp'), 'role': d.get('type'), 'kind': kind, 'text': text[:LOG_CHARS]})
    return {'session': sid, 'items': items[-LOG_MAX_ITEMS:]}, 200


def _ready(task, tasks, gates):
    """READY no se almacena: lo derivan las dependencias DONE y los gates requeridos aprobados (STD-RUN-001 §4).
    Una tarea BLOCKED o FAILED puede reiniciarse con las mismas condiciones (START_FROM de run_core)."""
    if task['status'] not in ('PENDING', 'BLOCKED', 'FAILED'): return False
    deps_ok = all(tasks.get(d, {}).get('status') == 'DONE' for d in task.get('depends_on', []))
    gates_ok = all(gates.get(g, {}).get('status') in GATE_OK for g in task.get('requires_gates', []))
    return deps_ok and gates_ok


def _read(rd, ws):
    """(run, plan, ledger, gates, origen). Un run legacy se lee con el lector de su familia, sin escribir nada."""
    kind = _legacy_kind(rd)
    if kind is None:
        run = _yaml(rd / 'run.yaml')
        return run, _yaml(rd / 'plan.yaml'), _yaml(rd / 'ledger.yaml'), _yaml(rd / 'gates.yaml'), 'STD-RUN-001'
    plan, led, gates, meta, _pathmap, _ws, _scope = run_core.LEGACY[kind][0](rd, ws)
    run = {'run_id': plan.get('run_id') or rd.name, 'status': 'LEGACY', 'meta': meta or {}, 'plugin_version': None, 'created_at': None}
    return run, plan, led, gates, kind


def attach_cmd(ws, plugin, run_id, task):
    """Comando para vincular la sesión de Claude Code que ejecuta la tarea (`attach-session`); None si el plugin no está en este repo."""
    wf = find_workflow(plugin, REPO_ROOT)
    if wf is None: return None
    return 'python "%s" attach-session --workspace "%s" --run-id %s --task %s' % (wf.as_posix(), pathlib.Path(ws).as_posix(), run_id, task)


def load_run(run_dir, ws, plugin):
    """Modelo completo de un run para el panel. Tolera ficheros ausentes (run antiguo o incompleto)."""
    rd = pathlib.Path(run_dir)
    run, plan, ledger, reg, origin = _read(rd, ws)
    reg = reg or {}
    led_tasks = ledger.get('tasks') or {}
    plan_tasks = plan.get('tasks') or []; plan_gates = plan.get('gates') or []
    status_of = {t['id']: (led_tasks.get(t['id']) or {}).get('status', 'PENDING') for t in plan_tasks}
    gate_status = {g['id']: (reg.get(g['id']) or {}).get('status', 'PENDING') for g in plan_gates}
    tasks_by_id = {tid: {'status': s} for tid, s in status_of.items()}
    gates_by_id = {gid: {'status': s} for gid, s in gate_status.items()}

    tasks = []
    for t in plan_tasks:
        st = led_tasks.get(t['id']) or {}
        ev = [_verify(e, rd, ws) for e in (st.get('evidence') or []) if isinstance(e, dict) and e.get('path')]
        tasks.append({'id': t['id'], 'skill': t.get('skill'), 'gate': t.get('gate'), 'depends_on': t.get('depends_on') or [],
                      'requires_gates': t.get('requires_gates') or [], 'status': status_of[t['id']],
                      'session': (led_tasks.get(t['id']) or {}).get('claude_session'),
                      'session_activity': _session_activity(status_of[t['id']], (led_tasks.get(t['id']) or {}).get('claude_session')),
                      'attach_cmd': attach_cmd(ws, plugin, rd.name, t['id']),
                      'ready': _ready({'status': status_of[t['id']], **t}, tasks_by_id, gates_by_id),
                      'updated_at': st.get('updated_at'), 'first_started_at': st.get('first_started_at'), 'finished_at': st.get('finished_at'),
                      'execution_count': st.get('execution_count'), 'at_risk': st.get('at_risk'), 'evidence': ev,
                      'outputs': [_verify({'path': o.get('path')}, rd, ws) | {'type': o.get('type'), 'kb': _kb_rel(o.get('path'), rd, ws)} for o in (t.get('outputs') or []) if isinstance(o, dict)]})

    gates = []
    for g in plan_gates:
        gs = reg.get(g['id']) or {}
        gates.append({'id': g['id'], 'title': g.get('title', g['id']), 'status': gate_status[g['id']], 'after': g.get('after') or [],
                      'requires': g.get('requires') or [], 'proposal': _proposal(gs.get('proposal'), rd, ws), 'decision': _decision(gs.get('decision'), rd, ws),
                      'artifacts': [_verify(a, rd, ws) | {'kb': _kb_rel(a.get('path'), rd, ws)} for a in (gs.get('artifacts') or []) if isinstance(a, dict) and a.get('path')],
                      'at_risk': gs.get('at_risk'), 'omitted': gs.get('omitted')})

    timeline = []
    for h in ledger.get('history') or []:
        timeline.append({'at': h.get('at'), 'text': '%s · %s → %s' % (h.get('task'), h.get('from'), h.get('to')), 'actor': h.get('actor'), 'reason': h.get('reason')})
    for e in _events(rd / 'events.jsonl'):
        text = ' · '.join('%s=%s' % (k, v) for k, v in e.items() if k != 'at') or 'evento'
        timeline.append({'at': e.get('at'), 'text': text, 'actor': None, 'reason': None})
    timeline.sort(key=lambda x: (_when(x['at']) is None, _when(x['at']) or 0))

    all_ev = [e for t in tasks for e in t['evidence']] + [a for g in gates for a in g['artifacts']]
    alerts = [e for e in all_ev if e['state'] in ('mismatch', 'missing')]
    blocked = [t for t in tasks if t['status'] in ('BLOCKED', 'FAILED')]
    return {
        'key': '%s/%s' % (plugin, run.get('run_id') or rd.name), 'plugin': plugin, 'run_id': run.get('run_id') or rd.name,
        'origin': origin, 'status': _run_status(run.get('status'), rd), 'created_at': run.get('created_at'), 'plugin_version': run.get('plugin_version'),
        'meta': run.get('meta') or {}, 'workspace_root': str(ws),
        'kpis': {'tasks_done': sum(t['status'] == 'DONE' for t in tasks), 'tasks_total': len(tasks),
                 'gates_approved': sum(g['status'] == 'APPROVED' for g in gates), 'gates_total': len(gates),
                 'evidence': len(all_ev), 'blocked': len(blocked), 'alerts': len(alerts)},
        'tasks': tasks, 'gates': gates, 'timeline': timeline,
    }


def _run_status(stored, rd):
    """Estado del run: run.yaml no se actualiza al cerrarse el run (queda IN_PROGRESS), así que se deriva de tareas y gates."""
    if stored != 'IN_PROGRESS': return stored
    tasks = ((_yaml(rd / 'ledger.yaml') or {}).get('tasks') or {}).values()
    gates = (_yaml(rd / 'gates.yaml') or {}).values()
    tasks_ok = bool(tasks) and all(isinstance(t, dict) and t.get('status') in ('DONE', 'SKIPPED') for t in tasks)
    gates_ok = all(isinstance(g, dict) and g.get('status') in GATE_OK for g in gates)
    return 'DONE' if tasks_ok and gates_ok else stored


def scan(ws):
    """Runs de todos los plugins del workspace, más recientes primero (los que no tienen fecha, al final)."""
    ws = pathlib.Path(ws)
    items = []
    for rd in (ws / '.iap_kbm').glob('*/runs/*'):
        if not rd.is_dir(): continue
        if not ((rd / 'run.yaml').is_file() or _legacy_kind(rd)): continue
        plugin = rd.parent.parent.name
        if (rd / 'run.yaml').is_file():
            run = _yaml(rd / 'run.yaml'); run_id = run.get('run_id') or rd.name
            status, created, scenario = run.get('status'), run.get('created_at'), (run.get('meta') or {}).get('scenario')
            status = _run_status(status, rd)
        else:
            run_id, status, created, scenario = rd.name, 'LEGACY', None, None
        items.append({'key': '%s/%s' % (plugin, run_id), 'plugin': plugin, 'run_id': run_id, 'status': status,
                      'created_at': created, 'scenario': scenario, 'origin': _legacy_kind(rd) or 'STD-RUN-001', 'dir': rd})
    items.sort(key=lambda x: (_when(x['created_at']) is not None, _when(x['created_at']) or 0), reverse=True)
    return items


def find_workflow(plugin, repo):
    """workflow.py del orquestador del plugin dentro del repositorio; None si el plugin no está en este repo."""
    found = sorted((pathlib.Path(repo) / 'plugins' / plugin / 'skills').glob('*/scripts/workflow.py'))
    return found[0] if found else None


def os_actor():
    """Actor humano inferido de la sesión del SO donde corre el visor (`human:<usuario>`), o None si no se puede inferir.
    Es declaración local, no autenticación."""
    try: name = getpass.getuser()
    except Exception: return None
    name = re.sub(r'[^\w.@-]', '_', name or '')[:64]
    return 'human:' + name if name else None


def python_cmd():
    """Intérprete para lanzar workflow.py. Empaquetado, sys.executable es el propio visor: se usa un Python instalado (IAP_PYTHON o el del PATH)."""
    if not FROZEN: return sys.executable
    return os.environ.get('IAP_PYTHON') or shutil.which('python') or shutil.which('py') or 'python'


def run_action(ws, item, body, repo=None, timeout=ACTION_TIMEOUT_S):
    """Ejecuta start / complete / approve-gate con workflow.py. Devuelve {ok, output|error}. Valida antes de lanzar."""
    repo = pathlib.Path(repo or REPO_ROOT)
    action = str(body.get('action') or '')
    if action not in ACTION_CMDS: return {'ok': False, 'error': 'acción no soportada'}
    task = str(body.get('task') or ''); gate = str(body.get('gate') or '')
    actor = str(body.get('actor') or ''); evidence = str(body.get('evidence') or '').strip()
    sid = str(body.get('session') or '').strip()
    args = ['--workspace', str(ws), '--run-id', item['run_id']]
    if action == 'attach':
        # La sesión la elige una persona en el visor; attach-session la valida y exige tarea IN_PROGRESS.
        if not TASK_RE.match(task): return {'ok': False, 'error': 'id de tarea no válido'}
        if not SESSION_RE.match(sid): return {'ok': False, 'error': 'id de sesión no válido'}
        args += ['--task', task]
    if action in ('start', 'complete'):
        if not TASK_RE.match(task): return {'ok': False, 'error': 'id de tarea no válido'}
        args += ['--task', task]
    if action == 'cancel':  # cancelar una tarea en curso: pasa a BLOCKED con motivo (puede volver a iniciarse)
        if not TASK_RE.match(task): return {'ok': False, 'error': 'id de tarea no válido'}
        reason = str(body.get('reason') or '').strip()
        if not reason or len(reason) > 300: return {'ok': False, 'error': 'cancelar una tarea requiere un motivo (máx. 300 caracteres)'}
        actor = os_actor() or actor
        args += ['--task', task, '--to', 'BLOCKED', '--reason', reason]
    if action == 'approve-gate':
        if not GATE_RE.match(gate): return {'ok': False, 'error': 'id de gate no válido'}
        if not evidence or len(evidence) > 300: return {'ok': False, 'error': 'aprobar un gate requiere una referencia de evidencia (máx. 300 caracteres)'}
        actor = os_actor() or actor  # se infiere del SO; el actor del cliente solo si no se puede inferir
        if not actor or not ACTOR_RE.match(actor) or not actor.startswith('human:'): return {'ok': False, 'error': 'no se puede inferir el actor: indica human:<id>'}
        args += ['--gate', gate, '--actor', actor, '--evidence', evidence]
    elif actor:
        if not ACTOR_RE.match(actor): return {'ok': False, 'error': 'actor no válido'}
        args += ['--actor', actor]
    if action in ('complete', 'review'):
        if not evidence or len(evidence) > 300: return {'ok': False, 'error': ('enviar a revisión' if action == 'review' else 'completar una tarea') + ' requiere una referencia de evidencia (máx. 300 caracteres)'}
        args += ['--evidence', evidence]
    wf = find_workflow(item['plugin'], repo)
    if wf is None: return {'ok': False, 'error': 'workflow.py de %s no está en este repositorio' % item['plugin']}
    cmd = [python_cmd(), str(wf), ACTION_CMDS[action], *args]
    try:
        # Sin la sesión del visor: una tarea iniciada desde la web no debe enlazarse a la sesión que arrancó el visor.
        env = {k: v for k, v in os.environ.items() if k != 'CLAUDE_CODE_SESSION_ID'}
        if action == 'attach': env['CLAUDE_CODE_SESSION_ID'] = sid  # attach-session toma la sesión elegida, no la del visor
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': 'la acción superó %d s' % timeout}
    out = (proc.stdout or '') + (proc.stderr or '')
    return {'ok': proc.returncode == 0, 'output': out.strip()[-2000:]} if proc.returncode == 0 else {'ok': False, 'error': out.strip()[-2000:] or 'error de workflow.py'}


def ask_run(run_dir, question, claude_cmd=('claude',), timeout=ASK_TIMEOUT_S):
    """Pregunta sobre un run con `claude -p` en modo solo lectura. Devuelve {ok, answer|error, cost_usd}."""
    rd = pathlib.Path(run_dir).resolve()
    prompt = ('Estás respondiendo sobre el run de workflow que está en el directorio actual (run.yaml, plan.yaml, ledger.yaml, '
              'gates.yaml, tasks/, gates/, events.jsonl o los ficheros legacy). Responde en español, cita los ficheros que uses '
              'y no modifiques nada. Pregunta: ' + question)
    cmd = [*claude_cmd, '-p', prompt, '--output-format', 'json', '--no-session-persistence',
           '--allowedTools', *ASK_TOOLS, '--disallowedTools', *ASK_DISALLOWED, '--add-dir', str(rd)]
    try:
        proc = subprocess.run(cmd, cwd=str(rd), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': 'la pregunta superó %d s' % timeout}
    except OSError as exc:
        return {'ok': False, 'error': 'no se pudo ejecutar claude: %s' % exc}
    try:
        out = json.loads(proc.stdout)
    except (json.JSONDecodeError, TypeError):
        return {'ok': False, 'error': 'salida no válida de claude (código %d): %s' % (proc.returncode, (proc.stderr or proc.stdout)[-300:])}
    if proc.returncode != 0 or out.get('is_error'):
        return {'ok': False, 'error': str(out.get('result') or 'error de claude')[:500]}
    return {'ok': True, 'answer': out.get('result') or '', 'cost_usd': out.get('total_cost_usd')}


def term_start(ws, repo, body):
    """«Ejecutar en terminal»: inicia la tarea si está pendiente y abre Claude Code en el workspace con su prompt.
    Devuelve (respuesta, código HTTP). La sesión queda vinculada al primer comando --task que ejecute."""
    if body.get('confirm') is not True: return {'error': 'confirma la acción en el panel'}, 400
    key, tid = str(body.get('key') or ''), str(body.get('task') or '')
    if not TASK_RE.match(tid): return {'error': 'id de tarea no válido'}, 400
    item = next((r for r in scan(ws) if r['key'] == key), None)
    if item is None: return {'error': 'run no encontrado'}, 404
    def estado():
        return next((x for x in load_run(item['dir'], ws, item['plugin'])['tasks'] if x['id'] == tid), None)
    try: task = estado()
    except Exception as exc: return {'error': 'no se pudo leer el run: %s' % exc}, 500
    if task is None: return {'error': 'tarea no encontrada'}, 404
    if task['status'] in run_core.START_FROM:
        if not ACTION_LOCK.acquire(blocking=False): return {'error': 'hay otra acción en curso'}, 429
        try: res = run_action(ws, item, {'action': 'start', 'task': tid}, REPO_ROOT)
        finally: ACTION_LOCK.release()
        if not res.get('ok'): return {'error': res.get('error') or 'no se pudo iniciar la tarea'}, 422
        task = estado()
    if task['status'] != 'IN_PROGRESS': return {'error': 'la tarea está %s' % task['status']}, 409
    claude = terminal.claude_bin()
    if claude is None: return {'error': 'no se encuentra el ejecutable claude en el PATH'}, 503
    wf = find_workflow(item['plugin'], repo or REPO_ROOT)
    comando = ('python "%s" complete --workspace "%s" --run-id %s --task %s --evidence <ruta>' % (wf.as_posix(), pathlib.Path(ws).as_posix(), item['run_id'], tid)) if wf else 'el workflow del plugin'
    prompt = ('Ejecuta la tarea %s del run %s (plugin %s) siguiendo su skill y el contrato del workflow. '
              'Los comandos del workflow con --task %s vinculan esta sesión automáticamente. '
              'Al terminar, registra el resultado con: %s' % (tid, item['run_id'], item['plugin'], tid, comando))
    sid = terminal.start([*claude, prompt], ws)
    if sid is None: return {'error': 'ya hay %d terminales abiertas' % terminal.MAX_SESSIONS}, 429
    return {'id': sid, 'task': tid, 'run': item['run_id']}, 200


class Handler(http.server.BaseHTTPRequestHandler):
    workspace = None  # fijado por make_server
    claude_cmd = ('claude',)
    repo = None  # raíz del repositorio (donde está plugins/); None = calcular desde server.py

    def _send(self, code, body, ctype):
        data = body if isinstance(body, bytes) else body.encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False, default=str), 'application/json; charset=utf-8')

    def do_GET(self):
        path = unquote(self.path.split('?', 1)[0])
        if path in ('/', '/index.html'):
            return self._send(200, PAGE.read_bytes().replace(b'__VIEWER_TOKEN__', TERM_TOKEN.encode()), 'text/html; charset=utf-8')
        if path == '/kb':
            return self._send(200, KB_PAGE.read_bytes(), 'text/html; charset=utf-8')
        if path == '/api/kb':
            return self._json(kb.list_docs(self.workspace))
        if path == '/api/kb/file':
            data, code = kb.read_doc(self.workspace, parse_qs(urlsplit(self.path).query).get('path', [''])[0])
            return self._json(data, code)
        if path == '/api/kb/graph':
            data, code = kb.graph(self.workspace, parse_qs(urlsplit(self.path).query).get('path', [''])[0])
            return self._json(data, code)
        if path == '/api/sessions':
            if self.client_address[0] not in LOCAL_ADDRS: return self._json({'error': 'solo se atiende desde localhost'}, 403)
            return self._json(recent_sessions())
        if path == '/api/tasklog':
            if self.client_address[0] not in LOCAL_ADDRS: return self._json({'error': 'solo se atiende desde localhost'}, 403)
            q = parse_qs(urlsplit(self.path).query)
            key, tid = (q.get('key') or [''])[0], (q.get('task') or [''])[0]
            item = next((r for r in scan(self.workspace) if r['key'] == key), None)
            if item is None: return self._json({'error': 'run no encontrado'}, 404)
            if not TASK_RE.match(tid): return self._json({'error': 'id de tarea no válido'}, 400)
            try:
                task = next((x for x in load_run(item['dir'], self.workspace, item['plugin'])['tasks'] if x['id'] == tid), None)
            except Exception as exc:
                return self._json({'error': 'no se pudo leer el run: %s' % exc}, 500)
            if not task or not task.get('session'): return self._json({'error': 'la tarea no tiene sesión registrada'}, 404)
            return self._json(*session_log(task['session']))
        if path.startswith('/api/term/'):
            if not self._term_ok(): return self._json({'error': 'no autorizado'}, 403)
            s = terminal.get(path[len('/api/term/'):])
            if s is None: return self._json({'error': 'sesión no encontrada'}, 404)
            try: pos = int((parse_qs(urlsplit(self.path).query).get('pos') or ['0'])[0])
            except ValueError: pos = 0
            return self._json(s.read_from(max(0, pos)))
        if path == '/api/whoami':
            who = os_actor()
            return self._json({'actor': who, 'inferred': who is not None, 'source': 'sesión del sistema operativo'})
        if path == '/api/runs':
            return self._json([{k: v for k, v in r.items() if k != 'dir'} for r in scan(self.workspace)])
        if path.startswith('/api/runs/'):
            key = path[len('/api/runs/'):]
            item = next((r for r in scan(self.workspace) if r['key'] == key), None)  # solo runs existentes: no se resuelve ruta libre
            if item is None: return self._json({'error': 'run no encontrado'}, 404)
            try:
                return self._json(load_run(item['dir'], self.workspace, item['plugin']))
            except Exception as exc:  # run dañado: se informa sin tumbar el panel
                return self._json({'error': 'no se pudo leer el run: %s' % exc}, 500)
        self._send(404, 'no encontrado', 'text/plain; charset=utf-8')

    def _term_ok(self):
        """Terminal: Host y Origin deben ser del propio visor (frena DNS rebinding y páginas ajenas) y el token debe coincidir."""
        port = self.server.server_address[1]
        hosts = {'127.0.0.1:%d' % port, 'localhost:%d' % port}
        origin = self.headers.get('Origin')
        if self.headers.get('Host') not in hosts or (origin and origin not in {'http://' + h for h in hosts}): return False
        return secrets.compare_digest(self.headers.get('X-Viewer-Token') or '', TERM_TOKEN)

    def _term_post(self, path):
        if not self._term_ok(): return self._json({'error': 'no autorizado'}, 403)
        try: body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        except (json.JSONDecodeError, ValueError): return self._json({'error': 'cuerpo JSON no válido'}, 400)
        if not isinstance(body, dict): return self._json({'error': 'cuerpo no válido'}, 400)
        if path == '/api/term/start': return self._json(*term_start(self.workspace, self.repo, body))
        parts = path[len('/api/term/'):].split('/')
        if len(parts) != 2: return self._json({'error': 'no encontrado'}, 404)
        sid, op = parts
        s = terminal.get(sid)
        if s is None: return self._json({'error': 'sesión no encontrada'}, 404)
        if op == 'input':
            s.write(str(body.get('data') or '')[:4096]); return self._json({'ok': True})
        if op == 'resize':
            try: rows, cols = max(5, min(300, int(body.get('rows') or 30))), max(20, min(400, int(body.get('cols') or 120)))
            except (TypeError, ValueError): return self._json({'error': 'tamaño no válido'}, 400)
            s.resize(rows, cols); return self._json({'ok': True})
        if op == 'close':
            terminal.close(sid); return self._json({'ok': True})
        return self._json({'error': 'no encontrado'}, 404)

    def do_POST(self):
        path = unquote(self.path.split('?', 1)[0])
        if self.client_address[0] not in LOCAL_ADDRS:
            return self._json({'error': 'solo se atiende desde localhost'}, 403)
        if path.startswith('/api/term/'): return self._term_post(path)
        if path.startswith('/api/ask/'): kind, key = 'ask', path[len('/api/ask/'):]
        elif path.startswith('/api/action/'): kind, key = 'action', path[len('/api/action/'):]
        else: return self._json({'error': 'no encontrado'}, 404)
        item = next((r for r in scan(self.workspace) if r['key'] == key), None)
        if item is None: return self._json({'error': 'run no encontrado'}, 404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        except (json.JSONDecodeError, ValueError):
            return self._json({'error': 'cuerpo JSON no válido'}, 400)
        if kind == 'action':
            if not ACTION_LOCK.acquire(blocking=False): return self._json({'error': 'hay otra acción en curso'}, 429)
            try:
                res = run_action(self.workspace, item, body, self.repo)
            finally:
                ACTION_LOCK.release()
            return self._json(res, 200 if res.get('ok') else 422)
        question = str(body.get('question') or '').strip()
        if not question or len(question) > ASK_MAX_CHARS:
            return self._json({'error': 'la pregunta debe tener entre 1 y %d caracteres' % ASK_MAX_CHARS}, 400)
        if not ASK_LOCK.acquire(blocking=False):
            return self._json({'error': 'hay otra pregunta en curso'}, 429)
        try:
            return self._json(ask_run(item['dir'], question, self.claude_cmd))
        finally:
            ASK_LOCK.release()

    def log_message(self, fmt, *args):
        pass  # sin ruido en consola


def make_server(workspace, host='127.0.0.1', port=8765, claude_cmd=('claude',), repo=None):
    handler = type('RunViewerHandler', (Handler,), {'workspace': pathlib.Path(workspace).resolve(), 'claude_cmd': tuple(claude_cmd), 'repo': repo})
    return http.server.ThreadingHTTPServer((host, port), handler)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Visor de runs (solo lectura)')
    ap.add_argument('--workspace', default='.'); ap.add_argument('--host', default='127.0.0.1'); ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--repo', default=None, help='raíz del repositorio con los workflow.py de los plugins (por defecto: el repo que contiene el visor o la carpeta actual si va empaquetado)')
    a = ap.parse_args(argv)
    global REPO_ROOT
    if a.repo: REPO_ROOT = pathlib.Path(a.repo).resolve()
    srv = make_server(a.workspace, a.host, a.port)
    print('Visor de runs en http://%s:%d (workspace: %s). Ctrl+C para salir.' % (a.host, srv.server_address[1], srv.RequestHandlerClass.workspace))
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()


if __name__ == '__main__':
    sys.exit(main())
