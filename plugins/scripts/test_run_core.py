import importlib.util, json, os, pathlib, subprocess, sys, tempfile, unittest
import yaml

HERE = pathlib.Path(__file__).resolve().parent
TOY = '''
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run_core
def build_plan(a):
    return {'tasks': [
        {'id': 'T01', 'skill': 'toy-a', 'gate': 'G1', 'depends_on': [], 'outputs': [{'type': 'DOC', 'path': 'design/docs/'}]},
        {'id': 'T02', 'skill': 'toy-b', 'gate': 'G2', 'depends_on': ['T01'], 'requires_gates': ['G1'], 'outputs': [{'type': 'REP', 'path': 'design/rep/'}]}],
        'gates': [{'id': 'G1', 'title': 'Uno', 'after': ['T01'], 'proposal': 'required'}, {'id': 'G2', 'title': 'Dos', 'after': ['T02'], 'requires': ['G1']}]}
def init_args(p): p.add_argument('--mode', default='greenfield')
SPEC = {'plugin': 'toy', 'orchestrator_root': '.iap_kbm/toy/runs', 'build_plan': build_plan, 'init_args': init_args, 'init_meta': lambda a: {'mode': a.mode}}
if __name__ == '__main__': run_core.main(SPEC)
'''


def fm(p): return p.read_text(encoding='utf-8').split('---')[1]


class Core(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name).resolve()
        self.ws = self.d / 'ws'; self.ws.mkdir(); (self.d / 'run_core.py').write_bytes((HERE / 'run_core.py').read_bytes()); (self.d / 'workflow.py').write_text(TOY, encoding='utf-8')
        self.run = self.ws / '.iap_kbm/toy/runs/r1'

    def tearDown(self): self.t.cleanup()

    def cli(self, *a, ok=True):
        env = {k: v for k, v in os.environ.items() if k != 'CLAUDE_CODE_SESSION_ID'}  # las pruebas no enlazan la sesión que las ejecuta
        r = subprocess.run([sys.executable, str(self.d / 'workflow.py'), a[0], '--workspace', str(self.ws), '--run-id', 'r1', *map(str, a[1:])], capture_output=True, text=True, env=env)
        if ok: self.assertEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout + r.stderr)
        else: self.assertNotEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout)
        return r

    def y(self, name): return yaml.safe_load((self.run / name).read_text(encoding='utf-8'))

    def doc(self, rel, ty):
        p = self.ws / rel; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\ntype: %s\nstatus: draft\nx-condition: READY\n---\n\ncuerpo\n' % ty, encoding='utf-8'); return p

    def ev(self, name='e.md'):
        p = self.ws / name; p.write_text('evidencia', encoding='utf-8'); return p

    def test_layout_and_init(self):
        self.cli('init', '--mode', 'brownfield')
        for n in ('run.yaml', 'plan.yaml', 'ledger.yaml', 'gates.yaml', 'events.jsonl'): self.assertTrue((self.run / n).is_file(), n)
        for p in ('tasks/T01/evidence', 'tasks/T02/evidence', 'gates/G1/evidence', 'gates/G2/evidence'): self.assertTrue((self.run / p).is_dir(), p)
        self.assertEqual(self.y('run.yaml')['meta'], {'mode': 'brownfield'}); self.assertEqual(self.y('gates.yaml')['G1']['status'], 'PENDING')
        self.cli('init', ok=False)  # ya existe
        self.assertFalse(list(self.run.rglob('*.json')))  # solo YAML (events.jsonl es el único JSON-lines)

    def test_cycle(self):
        self.cli('init'); e = self.ev(); d1 = self.doc('design/docs/a.md', 'DOC'); d2 = self.doc('design/rep/b.md', 'REP'); other = self.doc('design/otro/c.md', 'DOC')
        self.cli('start', '--task', 'T02', ok=False)                       # dependencias
        self.cli('start', '--task', 'T01'); self.cli('complete', '--task', 'T01', ok=False)  # sin evidencia
        self.cli('complete', '--task', 'T01', '--evidence', e); led = self.y('ledger.yaml')['tasks']['T01']
        self.assertEqual(led['status'], 'DONE'); self.assertTrue((self.run / led['evidence'][0]['path']).is_file()); self.assertEqual(led['evidence'][0]['path'], 'tasks/T01/evidence/e.md')
        self.cli('approve-gate', '--gate', 'G1', '--actor', 'human:t', '--evidence', 'MR-1', ok=False)   # exige propuesta READY
        self.cli('propose-gate', '--gate', 'G1', '--result', 'READY', '--check', 'c', '--evidence', 'r')
        self.cli('approve-gate', '--gate', 'G1', '--actor', 'agent:x', '--evidence', 'MR-1', ok=False)
        self.cli('approve-gate', '--gate', 'G1', '--actor', 'human:t', '--evidence', 'MR-1')
        self.assertIn('status: stable', fm(d1)); self.assertIn('x-condition: null', fm(d1)); self.assertIn('status: draft', fm(d2))
        g = self.y('gates.yaml')['G1']; self.assertEqual(g['status'], 'APPROVED'); self.assertEqual(g['decision']['actor'], 'human:t')
        self.assertTrue(any(a['path'] == 'design/docs/a.md' for a in g['artifacts'])); self.assertTrue((self.run / 'gates/G1/decision.yaml').is_file())
        self.cli('start', '--task', 'T02'); self.cli('complete', '--task', 'T02', '--evidence', e)
        self.cli('approve-gate', '--gate', 'G2', '--actor', 'human:t', '--evidence', 'MR-2'); self.assertIn('status: stable', fm(d2))
        self.cli('check')
        # reabrir G1: sus documentos vuelven a draft y G2 queda en riesgo
        self.cli('reopen-gate', '--gate', 'G1', '--actor', 'human:t', '--reason', 'cambio'); self.assertIn('status: draft', fm(d1)); self.assertIn('status: stable', fm(d2))
        self.assertEqual(self.y('gates.yaml')['G2']['at_risk']['because'], 'G1'); self.assertEqual(self.y('gates.yaml')['G1']['status'], 'REOPENED')
        self.assertEqual(self.y('ledger.yaml')['tasks']['T02']['at_risk']['because'], 'G1')
        self.cli('reopen-gate', '--gate', 'G2', '--actor', 'agent:x', '--reason', 'r', ok=False)
        self.cli('accept-risk', '--gate', 'G2', '--actor', 'human:t', '--reason', 'ok'); self.assertIsNone(self.y('gates.yaml')['G2']['at_risk'])
        self.cli('propose-gate', '--gate', 'G1', '--result', 'READY', '--check', 'c', '--evidence', 'r'); self.cli('approve-gate', '--gate', 'G1', '--actor', 'human:t', '--evidence', 'MR-3')
        # edición posterior a la aprobación: reabre el gate por drift
        d1.write_text(d1.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        r = self.cli('status'); self.assertIn('reabierto por edición', r.stderr); self.assertIn('status: draft', fm(d1)); self.assertEqual(self.y('gates.yaml')['G1']['status'], 'REOPENED')
        # reopen-task
        self.cli('propose-gate', '--gate', 'G1', '--result', 'READY', '--check', 'c', '--evidence', 'r'); self.cli('approve-gate', '--gate', 'G1', '--actor', 'human:t', '--evidence', 'MR-4')
        self.cli('reopen-task', '--task', 'T01', '--actor', 'human:t', '--reason', 'rehacer'); self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['status'], 'PENDING'); self.assertEqual(self.y('gates.yaml')['G1']['status'], 'REOPENED')
        self.assertIn('status: draft', fm(d1)); self.assertIn('status: draft', fm(other))
        self.assertTrue((self.run / 'events.jsonl').read_text(encoding='utf-8').count('\n') > 5)

    def test_run_yaml_se_cierra_y_se_reabre(self):
        self.cli('init'); e = self.ev(); self.doc('design/docs/a.md', 'DOC'); self.doc('design/rep/b.md', 'REP')
        self.assertEqual(self.y('run.yaml')['status'], 'IN_PROGRESS')
        self.cli('start', '--task', 'T01'); self.cli('complete', '--task', 'T01', '--evidence', e)
        self.cli('propose-gate', '--gate', 'G1', '--result', 'READY', '--check', 'c', '--evidence', 'r'); self.cli('approve-gate', '--gate', 'G1', '--actor', 'human:t', '--evidence', 'MR-1')
        self.assertEqual(self.y('run.yaml')['status'], 'IN_PROGRESS')                       # T02 y G2 pendientes
        self.cli('start', '--task', 'T02'); self.cli('complete', '--task', 'T02', '--evidence', e)
        self.cli('approve-gate', '--gate', 'G2', '--actor', 'human:t', '--evidence', 'MR-2')
        self.assertEqual(self.y('run.yaml')['status'], 'DONE'); self.assertIn('run_status', (self.run / 'events.jsonl').read_text(encoding='utf-8'))
        self.cli('reopen-task', '--task', 'T01', '--actor', 'human:t', '--reason', 'rehacer')
        self.assertEqual(self.y('run.yaml')['status'], 'IN_PROGRESS')                       # la reapertura deshace el cierre

    def test_registra_inicio_primera_ejecucion_cierre_y_contador(self):
        self.cli('init'); e = self.ev(); t = lambda: self.y('ledger.yaml')['tasks']['T01']
        self.assertEqual((t()['execution_count'], t()['first_started_at'], t()['finished_at']), (0, None, None))
        self.cli('start', '--task', 'T01'); first = t()['first_started_at']
        self.assertTrue(first); self.assertEqual(t()['execution_count'], 1); self.assertIsNone(t()['finished_at'])
        self.cli('update', '--task', 'T01', '--to', 'BLOCKED', '--reason', 'falta dato'); self.assertIsNone(t()['finished_at'])
        self.cli('start', '--task', 'T01'); self.assertEqual(t()['execution_count'], 2); self.assertEqual(t()['first_started_at'], first)
        self.cli('complete', '--task', 'T01', '--evidence', e); self.assertTrue(t()['finished_at']); self.assertEqual(t()['status'], 'DONE')
        self.cli('reopen-task', '--task', 'T01', '--actor', 'human:t', '--reason', 'rehacer'); self.assertIsNone(t()['finished_at'])
        self.cli('start', '--task', 'T01'); self.assertEqual((t()['execution_count'], t()['first_started_at']), (3, first))
        self.cli('complete', '--task', 'T01', '--evidence', e); self.assertTrue(t()['finished_at'])
        self.cli('update', '--task', 'T02', '--to', 'SKIPPED', '--reason', 'no aplica')
        t2 = self.y('ledger.yaml')['tasks']['T02']; self.assertTrue(t2['finished_at']); self.assertEqual((t2['execution_count'], t2['first_started_at']), (0, None))

    def test_check_detects_tampered_evidence(self):
        self.cli('init'); e = self.ev(); self.cli('start', '--task', 'T01'); self.cli('complete', '--task', 'T01', '--evidence', e)
        (self.run / 'tasks/T01/evidence/e.md').write_text('manipulada', encoding='utf-8'); self.assertIn('alterada', self.cli('check', ok=False).stdout)

    def test_auto_attach_en_el_primer_comando_de_la_sesion(self):
        self.cli('init'); self.cli('start', '--task', 'T01')
        self.assertIsNone(self.y('ledger.yaml')['tasks']['T01']['claude_session'])        # iniciada sin sesión (p. ej. desde el visor)
        sid = '0a1b2c3d-4e5f-6789-abcd-ef0123456789'
        env = dict(os.environ, CLAUDE_CODE_SESSION_ID=sid)
        r = subprocess.run([sys.executable, str(self.d / 'workflow.py'), 'update', '--workspace', str(self.ws), '--run-id', 'r1', '--task', 'T01', '--to', 'BLOCKED', '--reason', 'x'], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['claude_session'], sid)
        self.assertIn('"auto": true', (self.run / 'events.jsonl').read_text(encoding='utf-8'))
        self.cli('start', '--task', 'T01')                                                  # reinicio sin sesión en el entorno: conserva la sesión previa
        self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['claude_session'], sid)

    def test_usage_suma_tokens_del_transcript_sin_duplicados_y_dentro_de_la_ventana(self):
        import datetime as dt, unittest.mock as mock
        self.cli('init'); self.cli('start', '--task', 'T01')
        sid = '0a1b2c3d-4e5f-6789-abcd-ef0123456789'
        data = self.y('ledger.yaml'); data['tasks']['T01']['claude_session'] = sid
        (self.run / 'ledger.yaml').write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding='utf-8')
        cfg = pathlib.Path(self.t.name) / 'cfg'; (cfg / 'projects' / 'C--ws').mkdir(parents=True)
        ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        u = {'input_tokens': 3, 'output_tokens': 100, 'cache_creation_input_tokens': 50, 'cache_read_input_tokens': 1000}
        def line(stamp, mid, usage, typ='assistant'): return json.dumps({'type': typ, 'timestamp': stamp, 'message': {'id': mid, 'usage': usage}})
        rows = [line('2020-01-01T00:00:00.000Z', 'm0', u), line(ts, 'm1', u), line(ts, 'm1', u),   # m0 fuera de ventana; m1 repetido en dos líneas
                line(ts, 'm2', dict(u, output_tokens=7)), line(ts, 'm3', u, typ='user')]           # m3 no es del asistente
        (cfg / 'projects' / 'C--ws' / (sid + '.jsonl')).write_text('\n'.join(rows) + '\n', encoding='utf-8')
        with mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(cfg)}):
            self.assertIn('T01 ->', self.cli('usage').stdout)
        rec = yaml.safe_load((self.run / 'tasks/T01/usage.yaml').read_text(encoding='utf-8'))
        self.assertEqual({k: rec['usage'][k] for k in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'messages')},
                         {'input_tokens': 6, 'output_tokens': 107, 'cache_creation_input_tokens': 100, 'cache_read_input_tokens': 2000, 'messages': 2})
        self.assertEqual(rec['usage']['by_model'], [{'model': 'desconocido', 'effort': 'desconocido', 'input_tokens': 6, 'output_tokens': 107,
                                                    'cache_creation_input_tokens': 100, 'cache_read_input_tokens': 2000, 'thinking_tokens': 0, 'messages': 2}])
        self.assertEqual((rec['session'], rec['closed']), (sid, False))
        self.assertFalse((self.run / 'tasks/T02/usage.yaml').exists())                          # sin iniciar: no se mide
        with mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.d / 'vacio')}):
            self.cli('usage', '--only-task', 'T01')
        self.assertEqual(yaml.safe_load((self.run / 'tasks/T01/usage.yaml').read_text(encoding='utf-8'))['reason'], 'transcript no encontrado')

    def test_transcript_usage_desglosa_por_modelo_y_esfuerzo(self):
        import datetime as dt, importlib.util as iu
        spec = iu.spec_from_file_location('run_core_desglose', HERE / 'run_core.py'); run_core = iu.module_from_spec(spec); spec.loader.exec_module(run_core)
        now = dt.datetime.now(dt.timezone.utc); ts = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        sonnet = {'input_tokens': 5, 'output_tokens': 100, 'output_tokens_details': {'thinking_tokens': 40}, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 10}
        haiku = {'input_tokens': 1, 'output_tokens': 7, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 0}
        def row(mid, model, effort, usage): return json.dumps({'type': 'assistant', 'timestamp': ts, 'effort': effort, 'message': {'id': mid, 'model': model, 'usage': usage}})
        f = self.d / 'modelos.jsonl'
        f.write_text('\n'.join([row('a', 'claude-sonnet-5-5', 'high', sonnet), row('b', 'claude-haiku-5-5', 'medium', haiku),
                                row('a', 'claude-sonnet-5-5', 'high', sonnet)]) + '\n', encoding='utf-8')   # 'a' repetido: cuenta una vez
        out = run_core.transcript_usage(f, now - dt.timedelta(days=1), now + dt.timedelta(hours=1))
        self.assertEqual(out['output_tokens'], 107); self.assertEqual(out['thinking_tokens'], 40); self.assertEqual(out['messages'], 2)
        self.assertEqual([(r['model'], r['effort'], r['output_tokens'], r['thinking_tokens'], r['messages']) for r in out['by_model']],
                         [('claude-sonnet-5-5', 'high', 100, 40, 1), ('claude-haiku-5-5', 'medium', 7, 0, 1)])

    def test_cerrar_la_tarea_mide_sus_tokens_sin_bloquear_el_cierre(self):
        import datetime as dt, unittest.mock as mock
        self.cli('init'); e = self.ev(); self.cli('start', '--task', 'T01')
        sid = '1a2b3c4d-5e6f-7890-abcd-ef0123456789'
        data = self.y('ledger.yaml'); data['tasks']['T01']['claude_session'] = sid
        (self.run / 'ledger.yaml').write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding='utf-8')
        cfg = pathlib.Path(self.t.name) / 'cfg2'; (cfg / 'projects' / 'C--ws').mkdir(parents=True)
        ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        u = {'input_tokens': 4, 'output_tokens': 20, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 9}
        (cfg / 'projects' / 'C--ws' / (sid + '.jsonl')).write_text(json.dumps({'type': 'assistant', 'timestamp': ts, 'message': {'id': 'm1', 'usage': u}}) + '\n', encoding='utf-8')
        with mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(cfg)}):
            self.cli('complete', '--task', 'T01', '--evidence', e)                        # sin ejecutar `usage`
        rec = yaml.safe_load((self.run / 'tasks/T01/usage.yaml').read_text(encoding='utf-8'))
        self.assertEqual((rec['closed'], rec['usage']['output_tokens'], rec['usage']['messages']), (True, 20, 1))
        # sin transcript disponible: la tarea se cierra igual y el motivo queda en usage.yaml
        self.cli('reopen-task', '--task', 'T01', '--actor', 'human:t', '--reason', 'rehacer')
        self.cli('start', '--task', 'T01'); self.cli('complete', '--task', 'T01', '--evidence', e)
        self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['status'], 'DONE')
        self.assertEqual(yaml.safe_load((self.run / 'tasks/T01/usage.yaml').read_text(encoding='utf-8'))['reason'], 'transcript no encontrado')

    def test_evidence_must_live_in_workspace_and_exist(self):
        self.cli('init'); self.cli('start', '--task', 'T01'); out = self.d / 'fuera.md'; out.write_text('x', encoding='utf-8')
        self.cli('complete', '--task', 'T01', '--evidence', out, ok=False); self.cli('complete', '--task', 'T01', '--evidence', self.ws / 'no.md', ok=False)

    def test_submit_result_and_update(self):
        self.cli('init'); self.cli('start', '--task', 'T01'); eid = self.y('ledger.yaml')['tasks']['T01']['execution_id']; art = self.doc('design/docs/a.md', 'DOC')
        import hashlib
        res = self.d / 'res.yaml'; res.write_text(yaml.safe_dump({'task_id': 'T01', 'execution_id': 'otro', 'status': 'IN_REVIEW', 'artifacts': [{'path': 'design/docs/a.md', 'sha256': hashlib.sha256(art.read_bytes()).hexdigest()}]}), encoding='utf-8')
        self.cli('submit-result', '--result', res, ok=False)                                   # ejecución no vigente
        res.write_text(yaml.safe_dump({'task_id': 'T01', 'execution_id': eid, 'status': 'DONE'}), encoding='utf-8'); self.cli('submit-result', '--result', res, ok=False)  # un especialista no completa
        res.write_text(yaml.safe_dump({'task_id': 'T01', 'execution_id': eid, 'status': 'IN_REVIEW', 'artifacts': [{'path': 'design/docs/a.md', 'sha256': '0' * 64}]}), encoding='utf-8'); self.cli('submit-result', '--result', res, ok=False)
        res.write_text(yaml.safe_dump({'task_id': 'T01', 'execution_id': eid, 'status': 'IN_REVIEW', 'artifacts': [{'path': 'design/docs/a.md', 'sha256': hashlib.sha256(art.read_bytes()).hexdigest()}]}), encoding='utf-8')
        self.cli('submit-result', '--result', res); self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['status'], 'IN_REVIEW'); self.assertTrue((self.run / 'tasks/T01/result.yaml').is_file())
        self.cli('update', '--task', 'T01', '--to', 'BLOCKED', '--reason', 'falta dato'); self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['status'], 'BLOCKED')
        self.cli('update', '--task', 'T01', '--to', 'BLOCKED', '--reason', ' ', ok=False)

    def test_status_reports_ready(self):
        self.cli('init'); self.assertIn('ready:\n- T01', self.cli('status').stdout)

    def test_runid_validation_and_sync(self):
        r = subprocess.run([sys.executable, str(self.d / 'workflow.py'), 'init', '--workspace', str(self.ws), '--run-id', '../x'], capture_output=True, text=True); self.assertNotEqual(r.returncode, 0)
        s = subprocess.run([sys.executable, str(HERE / 'sync_core.py'), '--check'], capture_output=True, text=True); self.assertEqual(s.returncode, 0, s.stdout + s.stderr)


if __name__ == '__main__':
    unittest.main()
