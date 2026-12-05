import pathlib, sys, tempfile, unittest, yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'solution-ideation-orchestrator' / 'scripts'))
import workflow  # noqa: E402


class TestWorkflow(unittest.TestCase):
    def _init(self, ws, run_id, scenario, justification=None):
        argv = ['init', '--workspace', ws, '--run-id', run_id, '--scenario', scenario] + (['--justification', justification] if justification else [])
        return workflow.run_core.main(workflow.SPEC, argv)

    def test_greenfield_plan_yaml(self):
        with tempfile.TemporaryDirectory() as ws:
            self._init(ws, 'r1', 'greenfield')
            plan = yaml.safe_load((pathlib.Path(ws) / '.iap_kbm/solution-ideation/runs/r1/plan.yaml').read_text(encoding='utf-8'))
            self.assertEqual([t['gate'] for t in plan['tasks']], ['G1', 'G2', 'G3', 'G4', 'G5', 'G6'])
            self.assertTrue(plan['tasks'][0]['outputs'][0]['path'].startswith('design/ideation/r1/'))
            for f in ('run.yaml', 'ledger.yaml', 'gates.yaml'):
                self.assertTrue((pathlib.Path(ws) / '.iap_kbm/solution-ideation/runs/r1' / f).is_file(), f)

    def test_isolated_exige_justificacion(self):
        with tempfile.TemporaryDirectory() as ws:
            with self.assertRaises(SystemExit):
                self._init(ws, 'r2', 'isolated')
            self._init(ws, 'r3', 'isolated', 'exploración sin handoff')
            plan = yaml.safe_load((pathlib.Path(ws) / '.iap_kbm/solution-ideation/runs/r3/plan.yaml').read_text(encoding='utf-8'))
            self.assertNotIn('G6', [t['gate'] for t in plan['tasks']])


if __name__ == '__main__':
    unittest.main()
