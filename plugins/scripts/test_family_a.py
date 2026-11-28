"""Contrato STD-RUN-001 en la familia A: requirements-engineering, business-knowledge y project-management (script del plugin y de su orquestador)."""
import importlib.util, json, os, pathlib, time, subprocess, sys, tempfile, unittest
import yaml

PLUGINS = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = [('requirements-engineering', 'scripts'), ('requirements-engineering', 'skills/af-requirements-orchestrator/scripts'),
           ('business-knowledge', 'scripts'), ('business-knowledge', 'skills/biz-knowledge-orchestrator/scripts'),
           ('project-management', 'scripts'), ('project-management', 'skills/mgt-delivery-orchestrator/scripts')]


def fm(p): return p.read_text(encoding='utf-8').split('---')[1]


def load(plugin, loc):
    f = PLUGINS / plugin / loc / 'workflow.py'; s = importlib.util.spec_from_file_location('wf_%s_%d' % (plugin.replace('-', '_'), hash(loc) & 0xffff), f)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m, f


class Base(unittest.TestCase):
    plugin, loc = SCRIPTS[0]

    def setUp(self):
        self.wf, self.script = load(self.plugin, self.loc)
        self.t = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.t.name).resolve()
        self.run = self.ws / self.wf.ORCH_ROOT / 'RUN-1'; (self.ws / 'evidence.md').write_text('ok', encoding='utf-8')
        self.default = next(s for s, o in self.wf.SCENARIOS.items() if not o)

    def tearDown(self): self.t.cleanup()

    def cli(self, *a, ok=True):
        r = subprocess.run([sys.executable, str(self.script), a[0], '--workspace', str(self.ws), '--run-id', 'RUN-1', *map(str, a[1:])], capture_output=True, text=True)
        if ok: self.assertEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout + r.stderr)
        else: self.assertNotEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout)
        return r

    def y(self, name): return yaml.safe_load((self.run / name).read_text(encoding='utf-8'))

    def init(self, scenario=None, just=None, *extra):
        args = ['--scenario', scenario or self.default] + (['--justification', just] if just else []) + list(extra)
        return self.cli('init', *args)

    def tasks(self): return self.y('plan.yaml')['tasks']


def make(plugin, loc):
    class T(Base):
        pass
    T.plugin, T.loc = plugin, loc
    T.__name__ = 'T_%s_%s' % (plugin.replace('-', '_'), 'plugin' if loc == 'scripts' else 'skill')

    def test_layout_and_scenarios(self):
        for sc, omitted in self.wf.SCENARIOS.items():
            import shutil; shutil.rmtree(self.run, ignore_errors=True)
            self.init(sc, 'justificación de prueba' if omitted else None); self.cli('check')
            for n in ('run.yaml', 'plan.yaml', 'ledger.yaml', 'gates.yaml', 'events.jsonl'): self.assertTrue((self.run / n).is_file(), sc + ' ' + n)
            self.assertFalse(list(self.run.glob('*.json')))
            order = [g['id'] for g in self.y('plan.yaml')['gates']]
            for t in self.tasks(): self.assertLess(order.index(t['requires_gates'][0]), order.index(t['gate']), sc)
            self.assertEqual({g for g, v in self.y('gates.yaml').items() if v['status'] == 'OMITTED'}, set(omitted), sc)
            self.assertEqual(self.y('run.yaml')['plugin'], self.plugin)

    def test_omission_needs_justification(self):
        for sc, omitted in self.wf.SCENARIOS.items():
            if omitted: self.init(sc, ok=False) if False else self.assertNotEqual(subprocess.run([sys.executable, str(self.script), 'init', '--workspace', str(self.ws), '--run-id', 'X-' + sc, '--scenario', sc], capture_output=True, text=True).returncode, 0)

    def test_human_actor_order_and_evidence(self):
        self.init()
        self.cli('approve-gate', '--gate', 'G0', '--actor', 'agent', '--evidence', 'evidence.md', ok=False)
        self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', 'no-existe.md', ok=False)
        with tempfile.TemporaryDirectory() as fuera:
            f = pathlib.Path(fuera) / 'ev.md'; f.write_text('x', encoding='utf-8'); self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', f, ok=False)
        for malo in ('x', 'texto libre'): self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', malo, ok=False)
        r = self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', 'MR-12', ok=self.plugin == 'project-management')
        if self.plugin != 'project-management': self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', 'evidence.md')
        else: self.assertEqual(self.y('gates.yaml')['G0']['decision']['evidence'], 'MR-12')
        self.cli('approve-gate', '--gate', 'G2', '--actor', 'human:ana', '--evidence', 'evidence.md', ok=False)   # G1 sin aprobar
        if self.plugin != 'project-management': self.assertEqual(self.y('gates.yaml')['G0']['decision']['evidence']['path'], 'gates/G0/evidence/evidence.md')

    def test_review_is_mandatory_and_gate_entry_enforced(self):
        self.init(); first = self.tasks()[0]['id']; t0 = self.tasks()[0]
        self.cli('start', '--task', first, ok=False) if t0['requires_gates'] and not self.y('gates.yaml')[t0['requires_gates'][0]]['status'] in ('APPROVED', 'OMITTED') else None
        self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', 'evidence.md')
        self.cli('start', '--task', first, '--actor', 'agent:x')
        self.cli('complete', '--task', first, '--evidence', 'evidence.md', ok=False)          # debe pasar por revisión
        self.cli('review', '--task', first, '--evidence', 'no-existe.md', ok=False)
        self.cli('review', '--task', first, '--evidence', 'evidence.md', '--actor', 'agent:x'); self.cli('complete', '--task', first, '--evidence', 'evidence.md')
        self.assertEqual(self.y('ledger.yaml')['tasks'][first]['status'], 'DONE'); self.assertEqual(len(self.y('ledger.yaml')['history']), 3)

    def test_gate_cycle_detected(self):
        self.init(); p = self.y('plan.yaml'); t = next(t for t in p['tasks'] if t['requires_gates'] != ['G0'] and len(p['tasks']) > 1) if False else p['tasks'][1]
        t['requires_gates'] = [p['gates'][-1]['id']]; (self.run / 'plan.yaml').write_text(yaml.safe_dump(p), encoding='utf-8')
        self.assertIn('gate cycle', self.cli('check', ok=False).stdout)

    def drive(self, gates_upto=None):
        """Completa y aprueba todos los gates del run, creando un documento OKF por salida de cada tarea."""
        docs = {}
        for g in self.y('plan.yaml')['gates']:
            if self.y('gates.yaml')[g['id']]['status'] == 'OMITTED': continue
            for t in [t for t in self.tasks() if t['gate'] == g['id']]:
                self.cli('start', '--task', t['id'], '--actor', 'agent:x')
                for o in t['outputs']:
                    d = self.ws / o['path']; d.mkdir(parents=True, exist_ok=True); f = d / ('%s-%s.md' % (o['type'], t['id']))
                    f.write_text('---\ntype: %s\nstatus: draft\nx-condition: READY\n---\n\ncuerpo\n' % o['type'], encoding='utf-8'); docs.setdefault(g['id'], []).append((f, o['type'], t['id']))
                self.cli('review', '--task', t['id'], '--evidence', 'evidence.md'); self.cli('complete', '--task', t['id'], '--evidence', 'evidence.md')
            self.cli('approve-gate', '--gate', g['id'], '--actor', 'human:ana', '--evidence', 'evidence.md')
        return docs

    def test_promotion_and_reopen_cycle(self):
        self.init(); docs = self.drive(); all_docs = [x for v in docs.values() for x in v]
        for f, ty, tid in all_docs: self.assertIn('status: stable', fm(f), f.name); self.assertIn('x-condition: null', fm(f), f.name)
        self.cli('check')
        order = [g['id'] for g in self.y('plan.yaml')['gates']]; mid = next(g for g in order[1:-1] if docs.get(g)) if False else [g for g in order[1:-1] if docs.get(g)][0]
        shared_later = {ty for g in order[order.index(mid) + 1:] for _, ty, _ in docs.get(g, [])}
        own = [f for f, ty, _ in docs[mid] if ty not in shared_later]
        self.cli('reopen-gate', '--gate', mid, '--actor', 'agent:x', '--reason', 'r', ok=False)
        self.cli('reopen-gate', '--gate', mid, '--actor', 'human:ana', '--reason', 'cambio de alcance')
        for f in own: self.assertIn('status: draft', fm(f))
        last = order[-1]; self.assertEqual(self.y('gates.yaml')[last]['at_risk']['because'], mid)
        self.assertEqual(self.y('gates.yaml')[mid]['status'], 'REOPENED')
        self.cli('accept-risk', '--gate', last, '--actor', 'human:ana', '--reason', 'sin efecto'); self.assertIsNone(self.y('gates.yaml')[last]['at_risk'])
        self.cli('approve-gate', '--gate', mid, '--actor', 'human:ana', '--evidence', 'evidence.md')
        for f in own: self.assertIn('status: stable', fm(f))
        f = own[0]; f.write_text(f.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        self.assertIn('reabierto por edición', self.cli('status').stderr); self.assertIn('status: draft', fm(f))
        self.cli('approve-gate', '--gate', mid, '--actor', 'human:ana', '--evidence', 'evidence.md')
        tid = docs[mid][0][2]; self.cli('reopen-task', '--task', tid, '--actor', 'human:ana', '--reason', 'rehacer')
        self.assertEqual(self.y('ledger.yaml')['tasks'][tid]['status'], 'PENDING'); self.assertEqual(self.y('gates.yaml')[mid]['status'], 'REOPENED')

    def test_migrate_legacy_run(self):
        sc = self.default; w = self.wf; inc = [g for g in w.GATES]; tasks = []; prev = None
        for tid, skill, gate, outs in w.TASKS:
            deps = [d for d in getattr(w, 'DEPS', {}).get(tid, [])] or ([prev] if prev else [])
            tasks.append({'id': tid, 'skill': skill, 'depends_on': deps, 'outputs': outs, 'output_paths': {o: w.OUT_DIR.get(o, 'x/' + o) for o in outs},
                          'entry_gate': inc[inc.index(gate) - 1], 'gate': gate, 'pathmap_version': w.PATHMAP_VERSION}); prev = tid
        self.run.mkdir(parents=True); (self.ws / 'design').mkdir(); (self.ws / 'design/ev.md').write_text('ev', encoding='utf-8')
        first = tasks[0]['id']
        (self.run / 'execution-plan.json').write_text(json.dumps({'run_id': 'RUN-1', 'scenario': sc, 'workspace_root': str(self.ws), 'pathmap_version': w.PATHMAP_VERSION, 'omitted_gates': [], 'omission_justification': None, 'tasks': tasks}), encoding='utf-8')
        entries = [{'task_id': t['id'], 'skill': t['skill'], 'status': 'PENDING', 'attempt': 0, 'updated_at': None, 'actor': None, 'evidence': [], 'reason': None} for t in tasks]
        entries[0].update(status='NEEDS_REVIEW', attempt=1, evidence=['design/ev.md'], updated_at='2026-11-01T10:00:00+00:00', actor='agent')
        (self.run / 'task-ledger.json').write_text(json.dumps({'run_id': 'RUN-1', 'entries': entries, 'history': [{'task_id': first, 'from': 'IN_PROGRESS', 'to': 'NEEDS_REVIEW', 'at': '2026-11-01T10:00:00+00:00', 'actor': 'agent', 'reason': 'r'}]}), encoding='utf-8')
        gs = [{'id': g, 'status': 'NOT_READY', 'approver': None, 'decided_at': None, 'evidence': []} for g in w.GATES]
        gs[0].update(status='APPROVED', approver='human:ana', decided_at='2026-11-01T09:00:00+00:00', evidence=['design/ev.md'])
        (self.run / 'gate-register.json').write_text(json.dumps({'run_id': 'RUN-1', 'gates': gs}), encoding='utf-8')
        self.cli('migrate-run')
        self.assertTrue((self.run / 'legacy/execution-plan.json').is_file()); self.assertFalse((self.run / 'execution-plan.json').exists())
        led = self.y('ledger.yaml'); self.assertEqual(led['tasks'][first]['status'], 'IN_REVIEW'); self.assertEqual(led['history'][0]['to'], 'IN_REVIEW')
        self.assertEqual(led['tasks'][first]['evidence'][0]['path'], 'tasks/%s/evidence/ev.md' % first); self.assertTrue((self.run / led['tasks'][first]['evidence'][0]['path']).is_file())
        g0 = self.y('gates.yaml')['G0']; self.assertEqual((g0['status'], g0['decision']['actor']), ('APPROVED', 'human:ana'))
        self.assertEqual(self.y('gates.yaml')['G1']['status'], 'PENDING'); self.assertEqual(self.y('run.yaml')['migrated_from'], 'family-a')
        self.cli('check'); self.cli('migrate-run', ok=False)                                     # ya migrado

    def test_unrelated_documents_untouched(self):
        self.init(); self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', 'evidence.md')
        t0 = self.tasks()[0]; cnt = [x['type'] for t in self.tasks() for x in t['outputs']]; o = next(x for x in t0['outputs'] if cnt.count(x['type']) == 1); d = self.ws / o['path']; d.mkdir(parents=True, exist_ok=True)
        old = d / 'previo.md'; old.write_text('---\ntype: %s\nstatus: draft\n---\n' % o['type'], encoding='utf-8'); os.utime(old, (1, 1))
        self.cli('start', '--task', t0['id'], '--actor', 'agent:x'); time.sleep(0.05)
        new = d / 'nuevo.md'; new.write_text('---\ntype: %s\nstatus: draft\n---\n' % o['type'], encoding='utf-8')
        self.cli('review', '--task', t0['id'], '--evidence', 'evidence.md'); self.cli('complete', '--task', t0['id'], '--evidence', 'evidence.md')
        self.cli('approve-gate', '--gate', t0['gate'], '--actor', 'human:ana', '--evidence', 'evidence.md')
        self.assertIn('status: draft', fm(old)); self.assertIn('status: stable', fm(new))

    T.drive = drive
    for fn in (test_unrelated_documents_untouched, test_layout_and_scenarios, test_omission_needs_justification, test_human_actor_order_and_evidence, test_review_is_mandatory_and_gate_entry_enforced,
               test_gate_cycle_detected, test_promotion_and_reopen_cycle, test_migrate_legacy_run):
        setattr(T, fn.__name__, fn)
    return T


for _p, _l in SCRIPTS:
    _c = make(_p, _l); globals()[_c.__name__] = _c
del _c

if __name__ == '__main__':
    unittest.main()
