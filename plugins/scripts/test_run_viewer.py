"""Pruebas del visor de runs (run_viewer/server.py): modelo, READY derivado, verificación de evidencias y API HTTP."""
import hashlib, json, pathlib, sys, tempfile, threading, unittest, urllib.error, urllib.request

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'run_viewer'))
import server  # noqa: E402


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def _make_workspace(ws):
    """Un run de plugin `demo-plugin` con T01 DONE (evidencia válida), T02 DONE (evidencia alterada) y T03 listo (G1 aprobado)."""
    run = ws / '.iap_kbm' / 'demo-plugin' / 'runs' / 'r1'
    good = b'evidencia correcta'
    _write(run / 'tasks' / 'T01' / 'evidence' / 'a.md', 'evidencia correcta')
    _write(run / 'tasks' / 'T02' / 'evidence' / 'b.md', 'contenido cambiado')
    _write(run / 'run.yaml', yaml.safe_dump({'run_id': 'r1', 'plugin': 'demo-plugin', 'status': 'IN_PROGRESS', 'created_at': '2026-12-05T10:00:00-05:00',
                                             'plugin_version': '0.1.0', 'meta': {'scenario': 'greenfield', 'omitted_gates': []}}))
    _write(run / 'plan.yaml', yaml.safe_dump({'tasks': [
        {'id': 'T01', 'skill': 's1', 'gate': 'G1', 'depends_on': [], 'requires_gates': [], 'outputs': [{'type': 'SOL', 'path': 'design/x.md'}]},
        {'id': 'T02', 'skill': 's2', 'gate': 'G2', 'depends_on': ['T01'], 'requires_gates': ['G1'], 'outputs': []},
        {'id': 'T03', 'skill': 's3', 'gate': 'G3', 'depends_on': ['T01'], 'requires_gates': ['G1'], 'outputs': []}],
        'gates': [{'id': 'G1', 'title': 'Alcance', 'after': ['T01'], 'requires': []}, {'id': 'G2', 'title': 'Diseño', 'after': ['T02'], 'requires': ['G1']},
                  {'id': 'G3', 'title': 'Cierre', 'after': ['T03'], 'requires': ['G2']}]}))
    _write(run / 'ledger.yaml', yaml.safe_dump({'tasks': {
        'T01': {'status': 'DONE', 'evidence': [{'path': 'tasks/T01/evidence/a.md', 'sha256': hashlib.sha256(good).hexdigest()}], 'updated_at': '2026-12-05T10:05:00-05:00'},
        'T02': {'status': 'DONE', 'evidence': [{'path': 'tasks/T02/evidence/b.md', 'sha256': hashlib.sha256(b'original').hexdigest()}]},
        'T03': {'status': 'BLOCKED', 'evidence': [], 'at_risk': {'reason': 'falta fuente'}}},
        'history': [{'task': 'T01', 'from': 'IN_REVIEW', 'to': 'DONE', 'at': '2026-12-05T10:05:00-05:00', 'actor': 'human:ana'}]}))
    _write(run / 'gates.yaml', yaml.safe_dump({'G1': {'status': 'APPROVED', 'decision': {'actor': 'human:ana'}, 'artifacts': []},
                                               'G2': {'status': 'PENDING'}, 'G3': {'status': 'PENDING'}}))
    _write(run / 'events.jsonl', json.dumps({'run': 'r1', 'init': True, 'at': '2026-12-05T09:59:00-05:00'}) + '\n')
    return run


def _make_legacy_family_a(ws):
    """Run de la familia A (JSON): execution-plan.json + task-ledger.json + gate-register.json."""
    run = ws / '.iap_kbm' / 'legacy-plugin' / 'runs' / 'old1'
    _write(run / 'execution-plan.json', json.dumps({'run_id': 'old1', 'pathmap_version': '1.0.0', 'workspace_root': str(ws), 'tasks': [
        {'id': 'T01', 'skill': 's1', 'gate': 'G1', 'depends_on': [], 'entry_gate': 'G0', 'outputs': ['PCH'], 'output_paths': {'PCH': 'design/pch.md'}}]}))
    _write(run / 'task-ledger.json', json.dumps({'entries': [{'task_id': 'T01', 'status': 'READY', 'evidence': []}], 'history': []}))
    _write(run / 'gate-register.json', json.dumps({'gates': [
        {'id': 'G0', 'status': 'APPROVED', 'approver': 'human:ana', 'decided_at': '2026-12-01T10:00:00-05:00', 'evidence': ['MR-1']},
        {'id': 'G1', 'status': 'PENDING'}]}))
    return run


FAKE_CLAUDE = """import json, os, sys
args = sys.argv[1:]
if 'FAILTEST' in ' '.join(args):
    print(json.dumps({'type': 'result', 'is_error': True, 'result': 'simulado'})); sys.exit(1)
print(json.dumps({'type': 'result', 'is_error': False, 'result': ' '.join(args), 'cwd': os.getcwd(), 'total_cost_usd': 0.01}))
"""


def _fake_claude(d):
    f = pathlib.Path(d) / 'fake_claude.py'
    f.write_text(FAKE_CLAUDE, encoding='utf-8')
    return (sys.executable, str(f))


FAKE_WORKFLOW = """import sys
args = sys.argv[1:]
if 'FAILACTION' in ' '.join(args):
    print('transición no permitida'); sys.exit(3)
print('ejecutado: ' + ' '.join(args))
"""


def _fake_repo(d):
    wf = pathlib.Path(d) / 'repo' / 'plugins' / 'demo-plugin' / 'skills' / 'demo-orch' / 'scripts' / 'workflow.py'
    wf.parent.mkdir(parents=True, exist_ok=True)
    wf.write_text(FAKE_WORKFLOW, encoding='utf-8')
    return pathlib.Path(d) / 'repo'


class TestRunViewer(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)
        self.run = _make_workspace(self.ws)

    def tearDown(self):
        self._tmp.cleanup()

    def test_scan_encuentra_runs_de_cualquier_plugin(self):
        items = server.scan(self.ws)
        self.assertEqual([(i['plugin'], i['run_id']) for i in items], [('demo-plugin', 'r1')])

    def test_modelo_del_run(self):
        m = server.load_run(self.run, self.ws, 'demo-plugin')
        self.assertEqual(m['kpis'], {'tasks_done': 2, 'tasks_total': 3, 'gates_approved': 1, 'gates_total': 3, 'evidence': 2, 'blocked': 1, 'alerts': 1})
        t = {x['id']: x for x in m['tasks']}
        self.assertTrue(t['T03']['status'] == 'BLOCKED' and t['T03']['ready'])  # BLOCKED con deps DONE y gate aprobado: reiniciable

    def test_ready_derivado_de_dependencias_y_gates(self):
        t = {x['id']: x for x in server.load_run(self.run, self.ws, 'demo-plugin')['tasks']}
        # T02 está DONE: no es READY. T03 (PENDING) con deps DONE y gate aprobado sí lo es.
        led = self.run / 'ledger.yaml'
        data = yaml.safe_load(led.read_text(encoding='utf-8')); data['tasks']['T03'] = {'status': 'PENDING', 'evidence': []}
        led.write_text(yaml.safe_dump(data), encoding='utf-8')
        t = {x['id']: x for x in server.load_run(self.run, self.ws, 'demo-plugin')['tasks']}
        self.assertTrue(t['T03']['ready'])
        self.assertFalse(t['T02']['ready'])  # DONE, no PENDING

    def test_verificacion_de_evidencias(self):
        m = server.load_run(self.run, self.ws, 'demo-plugin')
        states = {e['path']: e['state'] for x in m['tasks'] for e in x['evidence']}
        self.assertEqual(states, {'tasks/T01/evidence/a.md': 'ok', 'tasks/T02/evidence/b.md': 'mismatch'})
        out = {o['path']: o['state'] for x in m['tasks'] for o in x['outputs']}
        self.assertEqual(out, {'design/x.md': 'missing'})

    def test_timeline_ordenada_por_tiempo(self):
        at = [e['at'] for e in server.load_run(self.run, self.ws, 'demo-plugin')['timeline']]
        self.assertEqual(at, ['2026-12-05T09:59:00-05:00', '2026-12-05T10:05:00-05:00'])

    def test_run_legacy_familia_a_se_lee_sin_escribir(self):
        run = _make_legacy_family_a(self.ws)
        before = sorted(f.name for f in run.iterdir())
        items = {i['key']: i for i in server.scan(self.ws)}
        self.assertEqual(items['legacy-plugin/old1']['origin'], 'family-a')
        m = server.load_run(run, self.ws, 'legacy-plugin')
        self.assertEqual(m['origin'], 'family-a')
        self.assertEqual(m['tasks'][0]['status'], 'PENDING')  # READY del legacy se muestra como PENDING
        self.assertTrue(m['tasks'][0]['ready'])  # G0 aprobado en el gate-register legacy
        self.assertEqual(m['kpis']['gates_approved'], 1)
        self.assertEqual(sorted(f.name for f in run.iterdir()), before)  # no crea ficheros STD-RUN-001

    def test_run_danado_no_tumba_el_listado(self):
        bad = self.ws / '.iap_kbm' / 'roto' / 'runs' / 'x'
        _write(bad / 'execution-plan.json', '{no es json')
        _write(bad / 'task-ledger.json', '{}')
        self.assertIn('roto/x', [i['key'] for i in server.scan(self.ws)])  # aparece en la lista
        srv = server.make_server(self.ws, '127.0.0.1', 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen('http://127.0.0.1:%d/api/runs/roto/x' % srv.server_address[1])
            self.assertEqual(ctx.exception.code, 500); ctx.exception.close()
            with urllib.request.urlopen('http://127.0.0.1:%d/api/runs' % srv.server_address[1]) as r:
                self.assertEqual(r.status, 200)
        finally:
            srv.shutdown(); srv.server_close()

    def test_ask_run_solo_lectura_y_sin_persistencia(self):
        out = server.ask_run(self.run, '¿Qué falta?', _fake_claude(self.ws))
        self.assertTrue(out['ok'])
        args = out['answer']
        for flag in ('--no-session-persistence', '--allowedTools', 'Read', '--disallowedTools', 'Bash', 'Write', '--add-dir'):
            self.assertIn(flag, args)
        self.assertIn('¿Qué falta?', args)

    def test_ask_run_error_de_claude(self):
        out = server.ask_run(self.run, 'FAILTEST', _fake_claude(self.ws))
        self.assertFalse(out['ok'])
        self.assertIn('simulado', out['error'])

    def test_ask_http(self):
        srv = server.make_server(self.ws, '127.0.0.1', 0, claude_cmd=_fake_claude(self.ws))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d' % srv.server_address[1]
        def post(path, body):
            req = urllib.request.Request(base + path, data=json.dumps(body).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                data = json.loads(e.read()); e.close(); return e.code, data
        try:
            code, data = post('/api/ask/demo-plugin/r1', {'question': 'hola'})
            self.assertEqual(code, 200); self.assertTrue(data['ok'])
            self.assertEqual(post('/api/ask/demo-plugin/r1', {'question': '  '})[0], 400)
            self.assertEqual(post('/api/ask/demo-plugin/r1', {'question': 'x' * (server.ASK_MAX_CHARS + 1)})[0], 400)
            self.assertEqual(post('/api/ask/no/existe', {'question': 'hola'})[0], 404)
        finally:
            srv.shutdown(); srv.server_close()

    def test_acciones_validan_antes_de_lanzar(self):
        repo = _fake_repo(self.ws)
        item = next(i for i in server.scan(self.ws) if i['run_id'] == 'r1')
        ok = server.run_action(self.ws, item, {'action': 'start', 'task': 'T03'}, repo)
        self.assertTrue(ok['ok']); self.assertIn('--task T03', ok['output'])
        self.assertFalse(server.run_action(self.ws, item, {'action': 'start', 'task': 'T1; rm'}, repo)['ok'])
        self.assertFalse(server.run_action(self.ws, item, {'action': 'complete', 'task': 'T03'}, repo)['ok'])
        from unittest import mock
        with mock.patch.object(server, 'os_actor', return_value=None):
            sin = server.run_action(self.ws, item, {'action': 'approve-gate', 'gate': 'G2', 'actor': 'human:ana', 'evidence': 'MR-9'}, repo)
            self.assertTrue(sin['ok']); self.assertIn('--actor human:ana', sin['output'])
            self.assertFalse(server.run_action(self.ws, item, {'action': 'approve-gate', 'gate': 'G2', 'actor': 'team:x', 'evidence': 'MR-9'}, repo)['ok'])
        appr_team = server.run_action(self.ws, item, {'action': 'approve-gate', 'gate': 'G2', 'actor': 'team:x', 'evidence': 'MR-1'}, repo)
        self.assertTrue(appr_team['ok']); self.assertIn('--actor ' + server.os_actor(), appr_team['output'])  # el actor del cliente se ignora
        self.assertFalse(server.run_action(self.ws, item, {'action': 'approve-gate', 'gate': 'G2', 'actor': 'human:ana', 'evidence': ''}, repo)['ok'])
        self.assertFalse(server.run_action(self.ws, item, {'action': 'borrar'}, repo)['ok'])
        appr = server.run_action(self.ws, item, {'action': 'approve-gate', 'gate': 'G2', 'actor': 'human:ana', 'evidence': 'MR-7'}, repo)
        self.assertTrue(appr['ok']); self.assertIn('--gate G2 --actor ' + server.os_actor() + ' --evidence MR-7', appr['output'])
        fail = server.run_action(self.ws, item, {'action': 'start', 'task': 'T02', 'actor': 'FAILACTION'}, repo)
        self.assertFalse(fail['ok'])

    def test_accion_http_solo_con_run_existente(self):
        repo = _fake_repo(self.ws)
        srv = server.make_server(self.ws, '127.0.0.1', 0, repo=repo)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d' % srv.server_address[1]
        def post(path, body):
            req = urllib.request.Request(base + path, data=json.dumps(body).encode('utf-8'), method='POST', headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                data = json.loads(e.read()); e.close(); return e.code, data
        try:
            self.assertEqual(post('/api/action/demo-plugin/r1', {'action': 'start', 'task': 'T03'})[0], 200)
            self.assertEqual(post('/api/action/demo-plugin/r1', {'action': 'approve-gate', 'gate': 'G2', 'evidence': ''})[0], 422)
            self.assertEqual(post('/api/action/no/existe', {'action': 'start', 'task': 'T01'})[0], 404)
        finally:
            srv.shutdown(); srv.server_close()

    def test_api_http_y_pagina(self):
        srv = server.make_server(self.ws, '127.0.0.1', 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d' % srv.server_address[1]
        try:
            with urllib.request.urlopen(base + '/') as r:
                self.assertIn(b'Panel de runs', r.read()); self.assertIn('text/html', r.headers['Content-Type'])
            with urllib.request.urlopen(base + '/api/runs') as r:
                self.assertEqual([x['key'] for x in json.loads(r.read())], ['demo-plugin/r1'])
            with urllib.request.urlopen(base + '/api/runs/demo-plugin/r1') as r:
                self.assertEqual(json.loads(r.read())['plugin'], 'demo-plugin')
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(base + '/api/runs/../../etc')
            self.assertEqual(ctx.exception.code, 404); ctx.exception.close()
        finally:
            srv.shutdown(); srv.server_close()


class TestCancelar(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)
        _make_workspace(self.ws)
        self.repo = _fake_repo(self.ws)
        self.item = next(i for i in server.scan(self.ws) if i['run_id'] == 'r1')

    def tearDown(self):
        self._tmp.cleanup()

    def test_cancelar_exige_motivo_y_usa_update_a_blocked(self):
        self.assertFalse(server.run_action(self.ws, self.item, {'action': 'cancel', 'task': 'T02'}, self.repo)['ok'])
        ok = server.run_action(self.ws, self.item, {'action': 'cancel', 'task': 'T02', 'reason': 'sin acceso'}, self.repo)
        self.assertTrue(ok['ok'])
        self.assertIn('update', ok['output']); self.assertIn('--to BLOCKED --reason sin acceso', ok['output'])


class TestEstadoDelRun(unittest.TestCase):
    def test_run_cerrado_se_deriva_de_tareas_y_gates(self):
        tmp = tempfile.TemporaryDirectory(); rd = pathlib.Path(tmp.name)
        try:
            (rd / 'ledger.yaml').write_text(yaml.safe_dump({'tasks': {'T01': {'status': 'DONE'}, 'T02': {'status': 'SKIPPED'}}}), encoding='utf-8')
            (rd / 'gates.yaml').write_text(yaml.safe_dump({'G1': {'status': 'APPROVED'}, 'G2': {'status': 'OMITTED'}}), encoding='utf-8')
            self.assertEqual(server._run_status('IN_PROGRESS', rd), 'DONE')
            (rd / 'ledger.yaml').write_text(yaml.safe_dump({'tasks': {'T01': {'status': 'DONE'}, 'T02': {'status': 'PENDING'}}}), encoding='utf-8')
            self.assertEqual(server._run_status('IN_PROGRESS', rd), 'IN_PROGRESS')
            self.assertEqual(server._run_status('CANCELLED', rd), 'CANCELLED')
        finally:
            tmp.cleanup()


class TestVincularSesionDesdeVisor(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)
        _make_workspace(self.ws)
        self.repo = _fake_repo(self.ws)
        self.item = next(i for i in server.scan(self.ws) if i['run_id'] == 'r1')

    def tearDown(self):
        self._tmp.cleanup()

    def test_valida_tarea_y_sesion_y_usa_attach_session(self):
        sid = '0a1b2c3d-4e5f-6789-abcd-ef0123456789'
        self.assertFalse(server.run_action(self.ws, self.item, {'action': 'attach', 'task': 'T02', 'session': 'nope'}, self.repo)['ok'])
        self.assertFalse(server.run_action(self.ws, self.item, {'action': 'attach', 'task': 'x', 'session': sid}, self.repo)['ok'])
        ok = server.run_action(self.ws, self.item, {'action': 'attach', 'task': 'T02', 'session': sid}, self.repo)
        self.assertTrue(ok['ok'], ok)
        self.assertIn('attach-session', ok['output']); self.assertIn('--task T02', ok['output'])


class TestActividadDeSesion(unittest.TestCase):
    def test_actividad_solo_para_in_progress_con_transcripcion(self):
        self.assertIsNone(server._session_activity('PENDING', '0a1b2c3d-4e5f-6789-abcd-ef0123456789'))
        self.assertIsNone(server._session_activity('IN_PROGRESS', None))
        self.assertIsNone(server._session_activity('IN_PROGRESS', 'no-es-un-uuid'))
        self.assertIsNone(server._session_activity('IN_PROGRESS', '0a1b2c3d-4e5f-6789-abcd-ef0123456789'))  # sin transcripción local


class TestReinicioDeTarea(unittest.TestCase):
    def test_ready_para_pending_blocked_y_failed_con_dependencias_cumplidas(self):
        tasks = {'T01': {'status': 'DONE'}, 'T02': {'status': 'PENDING'}}
        for st in ('PENDING', 'BLOCKED', 'FAILED'):
            self.assertTrue(server._ready({'status': st, 'depends_on': ['T01'], 'requires_gates': []}, tasks, {}), st)
        self.assertFalse(server._ready({'status': 'BLOCKED', 'depends_on': ['T02'], 'requires_gates': []}, tasks, {}))
        self.assertFalse(server._ready({'status': 'DONE', 'depends_on': [], 'requires_gates': []}, tasks, {}))
        self.assertFalse(server._ready({'status': 'IN_PROGRESS', 'depends_on': [], 'requires_gates': []}, tasks, {}))


class TestEnviarARevision(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)
        _make_workspace(self.ws)
        self.repo = _fake_repo(self.ws)
        self.item = next(i for i in server.scan(self.ws) if i['run_id'] == 'r1')

    def tearDown(self):
        self._tmp.cleanup()

    def test_exige_evidencia_y_llama_a_review(self):
        self.assertFalse(server.run_action(self.ws, self.item, {'action': 'review', 'task': 'T02'}, self.repo)['ok'])
        ok = server.run_action(self.ws, self.item, {'action': 'review', 'task': 'T02', 'evidence': 'MR-7'}, self.repo)
        self.assertTrue(ok['ok'], ok)
        self.assertIn('review', ok['output']); self.assertIn('--evidence MR-7', ok['output'])


class TestSesionEnAcciones(unittest.TestCase):
    def test_el_workflow_no_recibe_la_sesion_del_visor(self):
        from unittest import mock
        tmp = tempfile.TemporaryDirectory(); ws = pathlib.Path(tmp.name)
        try:
            _make_workspace(ws); repo = _fake_repo(ws)
            item = next(i for i in server.scan(ws) if i['run_id'] == 'r1')
            done = mock.Mock(returncode=0, stdout='ok', stderr='')
            with mock.patch.dict(server.os.environ, {'CLAUDE_CODE_SESSION_ID': 'sesion-del-visor'}),                  mock.patch.object(server.subprocess, 'run', return_value=done) as run:
                server.run_action(ws, item, {'action': 'start', 'task': 'T02'}, repo)
            self.assertNotIn('CLAUDE_CODE_SESSION_ID', run.call_args.kwargs['env'])
        finally:
            tmp.cleanup()


if __name__ == '__main__':
    unittest.main()
