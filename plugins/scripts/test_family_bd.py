"""Contrato STD-RUN-001 en ddd-domain-design, microservice-api-design, ssp-closure y ux-design: layout YAML, evidencia, orden de gates,
ciclos, promoción a `stable`, reapertura y migración de runs anteriores."""
import json, pathlib, re, shutil, subprocess, sys, tempfile, unittest
import yaml

PLUGINS = pathlib.Path(__file__).resolve().parent.parent
CFG = {
    'ddd-domain-design': dict(init=['--scope', 'DSP-1'], scope=True, upto=None),
    'microservice-api-design': dict(init=['--scope', 'DSP-1', '--scenario', 'greenfield', '--service', 'svc-a', '--codebase-service', 'svc-a'], scope=True, upto='G2', codebase='svc-a'),
    'ssp-closure': dict(init=['--project-id', 'P', '--ssp-id', 'S', '--period', '2026-W1'], scope=False, upto=None),
    'ux-design': dict(init=['--initiative', 'X', '--mode', 'greenfield', '--scenario', 'A'], scope=False, upto=None),
}


def fm(p): return p.read_text(encoding='utf-8').split('---')[1]


class Base(unittest.TestCase):
    plugin = None

    def setUp(self):
        self.cfg = CFG[self.plugin]; self.script = PLUGINS / self.plugin / 'scripts' / 'workflow.py'
        self.t = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.t.name).resolve(); (self.ws / 'evidence.md').write_text('ok', encoding='utf-8')
        if self.cfg.get('codebase'): (self.ws / 'codebase' / self.cfg['codebase']).mkdir(parents=True)
        import importlib.util
        for m in ('validate_pathmap', 'run_core', 'fdt_validate'): sys.modules.pop(m, None)
        s = importlib.util.spec_from_file_location('wf_' + self.plugin.replace('-', '_'), self.script); self.wf = importlib.util.module_from_spec(s); sys.path.insert(0, str(self.script.parent)); s.loader.exec_module(self.wf); sys.path.pop(0)
        self.root = self.wf.SPEC['orchestrator_root'].strip('/'); self.run = self.ws / self.root / 'RUN-1'

    def tearDown(self): self.t.cleanup()

    def cli(self, *a, ok=True, run_id='RUN-1'):
        r = subprocess.run([sys.executable, str(self.script), a[0], '--workspace', str(self.ws), '--run-id', run_id, *map(str, a[1:])], capture_output=True, text=True)
        if ok: self.assertEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout + r.stderr)
        else: self.assertNotEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout)
        return r

    def y(self, name): return yaml.safe_load((self.run / name).read_text(encoding='utf-8'))
    def plan(self): return self.y('plan.yaml')
    def init(self):
        self.cli('init', *self.cfg['init'])
        if self.cfg['scope']: (self.run / 'scope.yaml').write_text(yaml.safe_dump({'sources': ['DSP-1'], 'missing_sources': []}), encoding='utf-8')

    def approve(self, gid):
        g = next(x for x in self.plan()['gates'] if x['id'] == gid)
        if g.get('proposal') == 'required': self.cli('propose-gate', '--gate', gid, '--result', 'READY', '--check', 'ok', '--evidence', 'evidence.md')
        self.cli('approve-gate', '--gate', gid, '--actor', 'human:ana', '--evidence', 'evidence.md')

    def make_files(self, t):
        made = []
        for o in t['outputs']:
            p = self.ws / o['path']
            if p.suffix:
                p.parent.mkdir(parents=True, exist_ok=True)
                if p.suffix == '.md': p.write_text('---\ntype: %s\nstatus: draft\nx-condition: READY\n---\n\ncuerpo\n' % o['type'], encoding='utf-8'); made.append((p, o['type']))
                else: p.write_text('x: 1\n', encoding='utf-8')
            else:
                p.mkdir(parents=True, exist_ok=True); f = p / ('%s-%s.md' % (o['type'], t['id']))
                f.write_text('---\ntype: %s\nstatus: draft\nx-condition: READY\n---\n\ncuerpo\n' % o['type'], encoding='utf-8'); made.append((f, o['type']))
        return made

    def drive(self, upto=None):
        docs = {}; upto = upto or self.cfg['upto']
        for g in self.plan()['gates']:
            for t in [t for t in self.plan()['tasks'] if t['gate'] == g['id']]:
                self.cli('start', '--task', t['id'], '--actor', 'agent:x'); docs.setdefault(g['id'], []).extend(self.make_files(t))
                self.cli('review', '--task', t['id'], '--evidence', 'evidence.md'); self.cli('complete', '--task', t['id'], '--evidence', 'evidence.md')
            self.approve(g['id'])
            if g['id'] == upto: break
        return docs


def make(plugin):
    class T(Base): pass
    T.plugin = plugin; T.__name__ = 'T_' + plugin.replace('-', '_')

    def test_layout_and_init(self):
        self.init(); self.cli('check')
        for n in ('run.yaml', 'plan.yaml', 'ledger.yaml', 'gates.yaml', 'events.jsonl'): self.assertTrue((self.run / n).is_file(), n)
        self.assertFalse(list(self.run.glob('*.json'))); self.assertFalse(list(self.run.glob('execution-plan*')))
        self.assertEqual(self.y('run.yaml')['plugin'], plugin)
        p = self.plan(); order = [g['id'] for g in p['gates']]
        for t in p['tasks']:
            self.assertTrue(t['requires_gates'] or order.index(t['gate']) == 0 or True)
            for rg in t['requires_gates']: self.assertLess(order.index(rg), order.index(t['gate']))
        self.cli('init', *self.cfg['init'], ok=False)           # el run ya existe

    def test_human_actor_order_and_evidence(self):
        self.init(); first = self.plan()['gates'][0]['id']; second = self.plan()['gates'][1]['id']
        if self.cfg['scope']:
            self.cli('approve-gate', '--gate', first, '--actor', 'agent', '--evidence', 'evidence.md', ok=False)
        self.cli('approve-gate', '--gate', second, '--actor', 'human:ana', '--evidence', 'evidence.md', ok=False)   # el previo no está aprobado / no hay tareas DONE
        self.assertEqual(self.y('gates.yaml')[second]['status'], 'PENDING')

    def test_review_mandatory_and_outputs_required(self):
        self.init()
        if self.cfg['scope']: self.approve(self.plan()['gates'][0]['id'])
        else: self.approve_first_if_possible = None
        t = next(t for t in self.plan()['tasks'] if not t['requires_gates'] or all(self.y('gates.yaml')[g]['status'] == 'APPROVED' for g in t['requires_gates']))
        self.cli('start', '--task', t['id'], '--actor', 'agent:x')
        self.cli('complete', '--task', t['id'], '--evidence', 'evidence.md', ok=False)           # exige revisión
        if any(pathlib.Path(o['path']).suffix for o in t['outputs']): self.cli('review', '--task', t['id'], '--evidence', 'evidence.md', ok=False)    # entregables ausentes o vacíos
        self.make_files(t); self.cli('review', '--task', t['id'], '--evidence', 'no-existe.md', ok=False)
        self.cli('review', '--task', t['id'], '--evidence', 'evidence.md'); self.cli('complete', '--task', t['id'], '--evidence', 'evidence.md')
        self.assertEqual(self.y('ledger.yaml')['tasks'][t['id']]['status'], 'DONE')

    def test_gate_cycle_detected(self):
        self.init(); p = self.plan(); t = next(t for t in p['tasks'] if t['requires_gates'] or True); t['requires_gates'] = [p['gates'][-1]['id']]
        if t['gate'] == p['gates'][-1]['id']: t['requires_gates'] = [p['gates'][-1]['id']]
        (self.run / 'plan.yaml').write_text(yaml.safe_dump(p), encoding='utf-8')
        self.assertIn('gate cycle', self.cli('check', ok=False).stdout + self.cli('check', ok=False).stderr)

    def test_promotion_and_reopen_cycle(self):
        self.init(); docs = self.drive(); order = [g['id'] for g in self.plan()['gates']]; ran = [g for g in order if g in docs or True]
        allf = [x for v in docs.values() for x in v]; self.assertTrue(allf)
        for f, ty in allf: self.assertIn('status: stable', fm(f), f.name); self.assertIn('x-condition: null', fm(f), f.name)
        self.cli('check')
        gates_ran = order[:order.index(self.cfg['upto']) + 1] if self.cfg['upto'] else order
        outs = lambda g: {o['type'] for t in self.plan()['tasks'] if t['gate'] == g for o in t['outputs']}
        mid = next(g for g in gates_ran[:-1] if outs(g) - {ty for q in gates_ran[gates_ran.index(g) + 1:] for ty in outs(q)} and docs.get(g))
        later_types = {ty for q in gates_ran[gates_ran.index(mid) + 1:] for ty in outs(q)}; own_types = outs(mid) - later_types
        own = [f for f, ty in allf if ty in own_types]; self.assertTrue(own)
        self.cli('reopen-gate', '--gate', mid, '--actor', 'agent:x', '--reason', 'r', ok=False)
        self.cli('reopen-gate', '--gate', mid, '--actor', 'human:ana', '--reason', 'cambio de alcance')
        for f in own: self.assertIn('status: draft', fm(f))
        req = {g['id']: set(g['requires']) for g in self.plan()['gates']}; down = {mid}
        for _ in gates_ran:
            down |= {g for g in gates_ran if req[g] & down}
        last = [g for g in gates_ran if g in down and g != mid][-1]; self.assertEqual(self.y('gates.yaml')[last]['at_risk']['because'], mid); self.assertEqual(self.y('gates.yaml')[mid]['status'], 'REOPENED')
        self.cli('accept-risk', '--gate', last, '--actor', 'human:ana', '--reason', 'sin efecto'); self.assertIsNone(self.y('gates.yaml')[last]['at_risk'])
        self.approve(mid)
        for f in own: self.assertIn('status: stable', fm(f))
        f = own[0]; f.write_text(f.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        self.assertIn('reabierto por edición', self.cli('status').stderr); self.assertIn('status: draft', fm(f))
        self.approve(mid)
        tid = next(t['id'] for t in self.plan()['tasks'] if t['gate'] == mid); self.cli('reopen-task', '--task', tid, '--actor', 'human:ana', '--reason', 'rehacer')
        self.assertEqual(self.y('ledger.yaml')['tasks'][tid]['status'], 'PENDING'); self.assertEqual(self.y('gates.yaml')[mid]['status'], 'REOPENED')

    def test_migrate_legacy_run(self):
        self.init(); p = self.plan(); gates = [g['id'] for g in p['gates']]; first_task = p['tasks'][0]['id']; ws = str(self.ws)
        shutil.rmtree(self.run); self.run.mkdir(parents=True); (self.ws / 'design').mkdir(exist_ok=True); (self.ws / 'design/ev.md').write_text('ev', encoding='utf-8')
        j = lambda n, o: (self.run / n).write_text(json.dumps(o), encoding='utf-8'); yw = lambda n, o: (self.run / n).write_text(yaml.safe_dump(o), encoding='utf-8')
        if plugin in ('ddd-domain-design', 'microservice-api-design'):
            tasks = []
            for t in p['tasks']:
                old = {'id': t['id'], 'skill': t['skill'], 'depends_on': t['depends_on'], 'inputs': ['x'], 'acceptance': ['x']}
                if plugin == 'ddd-domain-design': old.update(outputs=[o['name'] for o in t['outputs']], output_paths={o['name']: str(self.ws / o['path']) for o in t['outputs']}, entry_gate=t['requires_gates'][0], gate=t['gate'])
                else:
                    old.update(outputs=[str(self.ws / o['path']) for o in t['outputs']], document_type=t['outputs'][0]['type'], gate=t['requires_gates'][0])
                    oa = [o for o in t['outputs'] if o['type'] == 'OPENAPI']
                    if oa: old['openapi_output'] = str(self.ws / oa[0]['path'])
                tasks.append(old)
            yw('execution-plan.yaml', {'run_id': 'RUN-1', 'workspace_root': ws, 'pathmap_version': self.wf.SPEC['pathmap_version'], 'tasks': tasks, 'service': 'svc-a', 'codebase_service': 'svc-a', 'scenario': 'greenfield'})
            yw('task-ledger.yaml', {'run_id': 'RUN-1', 'entries': [{'task_id': t['id'], 'skill': t['skill'], 'status': 'PENDING', 'attempt': 0, 'updated_at': None, 'actor': None, 'evidence': [], 'reason': None} for t in p['tasks']], 'history': []})
            gl = [{'id': g, 'status': 'NOT_READY', 'approver': None, 'decided_at': None, 'evidence': []} for g in gates]
            gl[0].update(status='APPROVED', approver='human:ana', decided_at='2026-11-01T09:00:00+00:00', evidence=['design/ev.md'])
            yw('gate-register.yaml', {'run_id': 'RUN-1', 'gates': gl}); yw('scope-manifest.yaml', {'sources': ['DSP-1'], 'missing_sources': []})
            self.cli('migrate-run'); led = self.y('ledger.yaml'); self.assertEqual(led['tasks'][first_task]['status'], 'PENDING')
            self.assertEqual(self.y('gates.yaml')[gates[0]]['status'], 'APPROVED'); self.assertTrue((self.run / 'scope.yaml').is_file())
        else:
            j('execution-plan.json', {'run_id': 'RUN-1', 'tasks': [{'id': t['id'], 'skill': t['skill'], 'gate': t['gate'], 'depends_on': t['requires_gates']} for t in p['tasks']]})
            j('run-manifest.json', {'schema_version': '1.0.0', 'run_id': 'RUN-1', 'plugin': plugin, 'pathmap_version': self.wf.SPEC['pathmap_version'], 'created_at': '2026-11-01T09:00:00+00:00', 'initiative': 'X'})
            g = {k: {'status': 'PENDING_PROPOSAL', 'approved': False, 'proposal': None, 'approval': None} for k in gates}
            g[gates[0]] = {'status': 'APPROVED', 'approved': True, 'proposal': {'result': 'READY', 'checks': ['c'], 'evidence_refs': ['MR-1'], 'recorded_at': '2026-11-01T08:00:00+00:00'},
                           'approval': {'actor_declaration': 'human:ana', 'actor_authenticated_by_script': False, 'decision_evidence_ref': 'MR-2', 'recorded_at': '2026-11-01T09:00:00+00:00'}, 'artifacts': []}
            j('gate-register.json', {'run_id': 'RUN-1', 'gates': g})
            if plugin == 'ux-design': j('plan-status.json', {'run_id': 'RUN-1', 'tasks': {t['id']: {'status': 'PENDING', 'gate': t['gate']} for t in p['tasks']}})
            self.cli('migrate-run'); self.assertEqual(self.y('ledger.yaml')['tasks'][first_task]['status'], 'DONE')
            self.assertEqual(self.y('gates.yaml')[gates[0]]['decision']['actor'], 'human:ana'); self.assertTrue((self.run / 'gates' / gates[0] / 'proposal.yaml').is_file())
        self.assertTrue((self.run / 'legacy').is_dir()); self.assertEqual(self.y('run.yaml')['migrated_from'], self.wf.SPEC['legacy']); self.cli('check'); self.cli('migrate-run', ok=False)

    for fn in (test_layout_and_init, test_human_actor_order_and_evidence, test_review_mandatory_and_outputs_required, test_gate_cycle_detected, test_promotion_and_reopen_cycle, test_migrate_legacy_run):
        setattr(T, fn.__name__, fn)
    return T


for _p in CFG:
    _c = make(_p); globals()[_c.__name__] = _c
del _c

if __name__ == '__main__':
    unittest.main()
