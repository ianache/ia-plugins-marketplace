"""architecture-design sobre STD-RUN-001: cadenas por escenario, manifiestos de salida, promoción a stable, reapertura y migración."""
import json, pathlib, subprocess, sys, tempfile, unittest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]; WF = str(ROOT / 'scripts' / 'workflow.py')
EXPECTED = {'greenfield': ['context-and-evidence-designer', 'asr-and-solution-designer', 'decision-governor', 'development-handoff'],
            'brownfield': ['context-and-evidence-designer', 'asr-and-solution-designer', 'decision-governor', 'conformance-assessor', 'development-handoff'],
            'evolution': ['context-and-evidence-designer', 'asr-and-solution-designer', 'decision-governor', 'conformance-assessor', 'evolution-governor', 'development-handoff']}
OMITTED = {'greenfield': ['G4', 'G5'], 'brownfield': ['G5'], 'evolution': []}
DOC = '---\ntype: ADR\nstatus: draft\nx-condition: READY\n---\n\ncuerpo\n'


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.t.name).resolve(); (self.ws / 'ev.md').write_text('ok', encoding='utf-8')
    def tearDown(self): self.t.cleanup()

    def cli(self, cmd, *a, run='R1', ok=True):
        r = subprocess.run([sys.executable, WF, cmd, '--workspace', str(self.ws), '--run-id', run, *map(str, a)], capture_output=True, text=True)
        (self.assertEqual if ok else self.assertNotEqual)(r.returncode, 0, cmd + ' ' + ' '.join(map(str, a)) + '\n' + r.stdout + r.stderr); return r
    def run_dir(self, run='R1'): return self.ws / '.iap_kbm/architecture-design/runs' / run
    def y(self, n, run='R1'): return yaml.safe_load((self.run_dir(run) / n).read_text(encoding='utf-8'))
    def manifest(self, t, outs):
        p = self.ws / ('m-%s.json' % t['id']); p.write_text(json.dumps({'producer': t['skill'], 'inputs': [], 'outputs': outs, 'sources': [], 'open_questions': [], 'gate': t['gate'], 'status': 'pending_human_review'}), encoding='utf-8'); return p
    def scope_ok(self, run='R1'):
        (self.run_dir(run) / 'scope.yaml').write_text(yaml.safe_dump({'sources': ['RCP-1'], 'missing_sources': [], 'adr_refs': []}), encoding='utf-8')

    def test_each_scenario_has_its_own_chain(self):
        for sc, names in EXPECTED.items():
            self.cli('init', '--scenario', sc, run=sc); p = self.y('plan.yaml', sc)
            self.assertEqual([t['skill'] for t in p['tasks']], ['architecture-' + n for n in names]); self.cli('check', run=sc)
            self.assertEqual([o['gate'] for o in self.y('run.yaml', sc)['meta']['omissions']], OMITTED[sc])
            order = [g['id'] for g in p['gates']]
            for t in p['tasks']: self.assertLess(order.index(t['requires_gates'][0]), order.index(t['gate']))
        self.assertFalse(list(self.run_dir('greenfield').glob('*.json')))

    def test_alias_unknown_and_overwrite(self):
        self.cli('init', '--scenario', 'continuous-governance', run='cg'); self.assertEqual(self.y('run.yaml', 'cg')['meta']['scenario'], 'evolution')
        self.cli('init', '--scenario', 'nope', run='x', ok=False); self.cli('init', '--scenario', 'evolution', run='cg', ok=False)

    def test_full_run_promotion_reopen_and_omissions(self):
        self.cli('init', '--scenario', 'greenfield'); self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:a', '--evidence', 'ev.md', ok=False)  # sin fuentes
        self.scope_ok(); self.cli('approve-gate', '--gate', 'G0', '--actor', 'agent', '--evidence', 'ev.md', ok=False); self.cli('approve-gate', '--gate', 'G0', '--actor', 'human:a', '--evidence', 'ev.md')
        docs = {}
        for t in self.y('plan.yaml')['tasks']:
            self.cli('start', '--task', t['id'], '--actor', 'agent:o'); self.cli('review', '--task', t['id'], '--evidence', 'ev.md', ok=False)     # sin manifiesto
            d = self.ws / 'architecture' / 'adrs' / (t['id'] + '.md'); d.write_text(DOC, encoding='utf-8'); docs[t['gate']] = d
            bad = self.ws / 'bad.json'; bad.write_text(json.dumps({'producer': 'otra', 'inputs': [], 'outputs': [], 'sources': [], 'open_questions': [], 'gate': t['gate'], 'status': 's'})); self.cli('review', '--task', t['id'], '--evidence', bad, ok=False)
            m = self.manifest(t, [str(d)]); self.cli('review', '--task', t['id'], '--evidence', m); self.cli('complete', '--task', t['id'], '--evidence', 'ev.md')
            if t['gate'] == 'G6': self.cli('approve-gate', '--gate', 'G6', '--actor', 'human:a', '--evidence', 'ev.md', ok=False)   # omisiones sin justificar
                
            if t['gate'] == 'G6':
                for g in ('G4', 'G5'): self.cli('justify-omission', '--gate', g, '--text', 'no aplica a greenfield')
            self.cli('approve-gate', '--gate', t['gate'], '--actor', 'human:a', '--evidence', 'ev.md')
            self.assertIn('status: stable', d.read_text(encoding='utf-8')); self.assertIn('x-condition: null', d.read_text(encoding='utf-8'))
        self.cli('check'); d = docs['G2']
        self.cli('reopen-gate', '--gate', 'G2', '--actor', 'human:a', '--reason', 'cambio'); self.assertIn('status: draft', d.read_text(encoding='utf-8'))
        self.assertEqual(self.y('gates.yaml')['G3']['at_risk']['because'], 'G2'); self.assertEqual(self.y('gates.yaml')['G2']['status'], 'REOPENED')
        self.cli('approve-gate', '--gate', 'G2', '--actor', 'human:a', '--evidence', 'ev.md'); self.assertIn('status: stable', d.read_text(encoding='utf-8'))
        d.write_text(d.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        self.assertIn('reabierto por edición', self.cli('status').stderr)

    def test_migrate_legacy_state_json(self):
        self.cli('init', '--scenario', 'greenfield'); p = self.y('plan.yaml'); import shutil; shutil.rmtree(self.run_dir()); self.run_dir().mkdir(parents=True)
        j = lambda n, o: (self.run_dir() / n).write_text(json.dumps(o), encoding='utf-8')
        j('execution-plan.json', {'run_id': 'R1', 'scenario': 'greenfield', 'tasks': [dict(id=t['id'], skill=t['skill'], depends_on=t['depends_on'], entry_gate=t['requires_gates'][0], gate=t['gate'], optional=False) for t in p['tasks']], 'omissions': []})
        gates = {g['id']: {'status': 'pending_human_approval', 'approver': None, 'decided_at': None, 'evidence': None} for g in p['gates']}
        gates['G0'] = {'status': 'approved', 'approver': 'human:ana', 'decided_at': '2026-11-01T09:00:00+00:00', 'evidence': 'ev.md', 'artifacts': []}
        j('state.json', {'run_id': 'R1', 'scenario': 'greenfield', 'gates': gates, 'omissions': [{'gate': 'G4', 'skill': 'x', 'justification': None}],
                         'tasks': [{'id': t['id'], 'skill': t['skill'], 'status': 'PENDING', 'attempt': 0, 'history': []} for t in p['tasks']]})
        j('scope-manifest.json', {'scenario': 'greenfield', 'sources': ['RCP-1'], 'adr_refs': [], 'missing_sources': []}); j('routing-contracts.json', {'pathmap_version': '1.2.0', 'document_type_paths': {}})
        self.cli('migrate-run'); self.assertTrue((self.run_dir() / 'legacy' / 'state.json').is_file()); self.assertEqual(self.y('gates.yaml')['G0']['decision']['actor'], 'human:ana')
        self.assertEqual(self.y('run.yaml')['migrated_from'], 'architecture-state-json'); self.cli('check'); self.cli('migrate-run', ok=False)


if __name__ == '__main__': unittest.main()
