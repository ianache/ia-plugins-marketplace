import unittest, subprocess, tempfile, pathlib, json, sys, shutil
import yaml
SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts/workflow.py'
GATE_OF = {'dm-schema-reconstruction-analyzer': 'G1', 'dm-data-boundary-designer': 'G2', 'dm-logical-model-designer': 'G3', 'dm-physical-model-designer': 'G4', 'dm-database-migration-designer': 'G5', 'dm-data-design-validator': 'G6'}
EXPECTED = {'greenfield': ['dm-data-boundary-designer', 'dm-logical-model-designer', 'dm-physical-model-designer', 'dm-database-migration-designer', 'dm-data-design-validator'],
            'brownfield': ['dm-schema-reconstruction-analyzer', 'dm-data-boundary-designer', 'dm-data-design-validator'],
            'evolution': ['dm-schema-reconstruction-analyzer', 'dm-data-boundary-designer', 'dm-logical-model-designer', 'dm-physical-model-designer', 'dm-database-migration-designer', 'dm-data-design-validator']}


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.w = pathlib.Path(self.t.name).resolve(); (self.w / 'ev.txt').write_text('x', encoding='utf-8')
    def tearDown(self): self.t.cleanup()
    def call(self, command, *args, ok=True):
        p = subprocess.run([sys.executable, str(SCRIPT), command, '--workspace', str(self.w), '--run-id', 'case', *args], capture_output=True, text=True)
        self.assertEqual(p.returncode == 0, ok, command + ' ' + ' '.join(args) + '\n' + p.stdout + p.stderr); return p
    def run_dir(self): return self.w / '.iap_kbm/data-modeling-database-design/runs/case'
    def y(self, n): return yaml.safe_load((self.run_dir() / n).read_text(encoding='utf-8'))
    def tasks(self): return self.y('plan.yaml')['tasks']
    def scope(self):
        s = self.y('scope.yaml'); s.update(sources=['x.md'], adr_refs=['ADR-1']); (self.run_dir() / 'scope.yaml').write_text(yaml.safe_dump(s), encoding='utf-8')
    def make(self, t):
        for o in t['outputs']:
            f = self.w / o['path']; f.parent.mkdir(parents=True, exist_ok=True); f.write_text('---\ntype: %s\nstatus: draft\nx-condition: READY\n---\n\ncuerpo\n' % o['type'], encoding='utf-8')
    def fm(self, t): return (self.w / t['outputs'][0]['path']).read_text(encoding='utf-8').split('---')[1]

    def test_gate_numbers_are_fixed_per_skill_and_chain(self):
        for sc, skills in EXPECTED.items():
            shutil.rmtree(self.run_dir(), ignore_errors=True); self.call('init', '--scenario', sc); ts = self.tasks()
            self.assertEqual(skills, [t['skill'] for t in ts]); self.assertEqual([GATE_OF[s] for s in skills], [t['gate'] for t in ts])
            self.assertEqual(['G0'], ts[0]['requires_gates']); self.assertEqual([t['gate'] for t in ts[:-1]], [t['requires_gates'][0] for t in ts[1:]])
            self.call('check'); self.assertFalse(list(self.run_dir().glob('*.json')))
        self.call('init', '--scenario', 'greenfield', ok=False)

    def test_greenfield_has_no_as_is_and_has_initial_migration(self):
        self.call('init', '--scenario', 'greenfield'); sk = [t['skill'] for t in self.tasks()]
        self.assertNotIn('dm-schema-reconstruction-analyzer', sk); self.assertIn('dm-database-migration-designer', sk)

    def test_gate_cannot_skip_previous_gate_of_the_scenario(self):
        self.call('init', '--scenario', 'brownfield'); self.call('approve-gate', '--gate', 'G0', '--actor', 'human:r', '--evidence', 'MR-1', ok=False)   # sin fuentes ni ADR
        self.scope(); self.call('approve-gate', '--gate', 'G0', '--actor', 'human:r', '--evidence', 'MR-1')
        for g, who in (('G6', 'human:r'), ('G2', 'human:r'), ('G1', 'agent:x')): self.call('approve-gate', '--gate', g, '--actor', who, '--evidence', 'MR-1', ok=False)

    def test_task_states_and_review(self):
        self.call('init', '--scenario', 'evolution'); self.scope(); self.call('approve-gate', '--gate', 'G0', '--actor', 'human:r', '--evidence', 'MR-1')
        self.call('start', '--task', 'T02', '--actor', 'a', ok=False)            # T01 no está DONE
        self.call('complete', '--task', 'T01', '--evidence', 'ev.txt', ok=False)
        self.call('start', '--task', 'T01', '--actor', 'a'); self.call('complete', '--task', 'T01', '--evidence', 'ev.txt', ok=False)   # exige review
        self.call('review', '--task', 'T01', '--evidence', 'ev.txt', ok=False)   # entregable ausente
        self.make(self.tasks()[0]); self.call('review', '--task', 'T01', '--evidence', 'nada.txt', ok=False)
        self.call('update', '--task', 'T01', '--to', 'BLOCKED', '--reason', 'falta fuente', '--actor', 'a'); self.assertEqual('BLOCKED', self.y('ledger.yaml')['tasks']['T01']['status'])
        self.call('start', '--task', 'T01', '--actor', 'a'); self.call('review', '--task', 'T01', '--evidence', 'ev.txt'); self.call('complete', '--task', 'T01', '--evidence', 'ev.txt')
        self.assertEqual('DONE', self.y('ledger.yaml')['tasks']['T01']['status']); self.call('start', '--task', 'T01', '--actor', 'a', ok=False)
        self.assertTrue((self.run_dir() / 'tasks/T01/evidence/ev.txt').is_file())

    def test_promotion_shared_ldm_and_reopen(self):
        self.call('init', '--scenario', 'greenfield'); self.scope(); self.call('approve-gate', '--gate', 'G0', '--actor', 'human:r', '--evidence', 'MR-1')
        for t in self.tasks():
            self.call('start', '--task', t['id'], '--actor', 'a'); self.make(t); self.call('review', '--task', t['id'], '--evidence', 'ev.txt'); self.call('complete', '--task', t['id'], '--evidence', 'ev.txt')
            self.call('approve-gate', '--gate', t['gate'], '--actor', 'human:r', '--evidence', 'ev.txt')
            ldm = self.w / 'design/database/case/to-be/logical-data-model.md'
            if t['gate'] == 'G2': self.assertIn('status: draft', ldm.read_text(encoding='utf-8'))      # el LDM se promueve al cerrar G3
            else: self.assertIn('status: stable', (self.w / t['outputs'][0]['path']).read_text(encoding='utf-8')); self.assertIn('x-condition: null', self.fm(t))
        self.call('check'); self.call('reopen-gate', '--gate', 'G4', '--actor', 'agent', '--reason', 'r', ok=False)
        self.call('reopen-gate', '--gate', 'G4', '--actor', 'human:r', '--reason', 'cambio'); self.assertIn('status: draft', self.fm(next(t for t in self.tasks() if t['gate'] == 'G4')))
        self.assertEqual(self.y('gates.yaml')['G5']['at_risk']['because'], 'G4'); self.call('accept-risk', '--gate', 'G5', '--actor', 'human:r', '--reason', 'ok')
        self.call('approve-gate', '--gate', 'G4', '--actor', 'human:r', '--evidence', 'ev.txt')
        pdm = self.w / 'design/database/case/to-be/physical-data-model.md'; pdm.write_text(pdm.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        self.assertIn('reabierto por edición', self.call('status').stderr); self.assertIn('status: draft', pdm.read_text(encoding='utf-8'))
        self.call('reopen-task', '--task', 'T01', '--actor', 'human:r', '--reason', 'rehacer'); self.assertEqual(self.y('ledger.yaml')['tasks']['T01']['status'], 'PENDING')

    def test_migrate_legacy_run(self):
        self.call('init', '--scenario', 'brownfield'); ts = self.tasks(); shutil.rmtree(self.run_dir()); self.run_dir().mkdir(parents=True); j = lambda n, o: (self.run_dir() / n).write_text(json.dumps(o), encoding='utf-8')
        j('execution-plan.json', {'schema_version': '2', 'scenario': 'brownfield', 'design_root': 'x', 'history': [], 'tasks': [dict(id=t['id'], skill=t['skill'], depends_on=t['depends_on'], state='PENDING', entry_gate=t['requires_gates'][0], completion_gate=t['gate'], evidence=[]) for t in ts]})
        j('gate-register.json', {'G0': {'approved': True, 'actor': 'human:ana', 'evidence': 'MR-1', 'at': '2026-11-01T09:00:00+00:00'}, **{t['gate']: {'approved': False, 'actor': None, 'evidence': None} for t in ts}})
        j('scope-manifest.json', {'scenario': 'brownfield', 'sources': ['x'], 'adr_refs': ['A'], 'service_ids': [], 'bounded_context_ids': [], 'schema_ids': []})
        self.call('migrate-run'); self.assertEqual(self.y('gates.yaml')['G0']['decision']['actor'], 'human:ana'); self.assertTrue((self.run_dir() / 'legacy/gate-register.json').is_file())
        self.assertEqual(self.y('run.yaml')['migrated_from'], 'dm-execution-plan-json'); self.call('check'); self.call('migrate-run', ok=False)


if __name__ == '__main__': unittest.main()


class ValidatorsTest(unittest.TestCase):
 def test_plantillas_ldm_pdm_dbm_dbr_pasan_validate_okf(self):
  # D-06: los skills mandan ejecutar validadores; deben existir y aceptar las plantillas del plugin
  root=pathlib.Path(__file__).resolve().parents[1]
  for t in ('ldm','pdm','dbm','dbr'):
   p=subprocess.run([sys.executable,str(root/'scripts/validate_okf.py'),str(root/'templates'/f'{t}-okf.md')],capture_output=True,text=True)
   self.assertEqual(p.returncode,0,p.stdout+p.stderr)
 def test_validate_okf_rechaza_tipo_no_registrado_y_skills_delegan(self):
  root=pathlib.Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as td:
   f=pathlib.Path(td)/'x.md';f.write_text((root/'templates/ldm-okf.md').read_text(encoding='utf-8').replace('type: LDM','type: ZZZ'),encoding='utf-8')
   self.assertNotEqual(subprocess.run([sys.executable,str(root/'scripts/validate_okf.py'),str(f)],capture_output=True).returncode,0)
  for v in root.glob('skills/dm-*/scripts/validate.py'):
   self.assertEqual(subprocess.run([sys.executable,str(v),str(root/'templates/ldm-okf.md')],capture_output=True).returncode,0,v)
  self.assertEqual(len(list(root.glob('skills/dm-*/scripts/validate.py'))),6)
