"""Run STD-RUN-001 sobre iap_kbm_core: init, gates y ubicación de los artefactos en codebase/<AUT>/."""
import json, os, pathlib, subprocess, sys, tempfile, unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
WF = PLUGIN / 'scripts' / 'workflow.py'
RUN = 'RUN-20261229-001'


def wf(ws, *cmd):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    return subprocess.run([sys.executable, str(WF), *cmd, '--workspace', str(ws), '--run-id', RUN],
                          capture_output=True, env=env, encoding='utf-8', errors='replace')


class RunFlowTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_init_crea_run_con_aut_y_plan_bajo_codebase(self):
        r = wf(self.ws, 'init', '--aut', 'shop-web', '--component', 'micro-ui', '--scenario', 'greenfield')
        self.assertEqual(r.returncode, 0, r.stderr)
        run_dir = self.ws / '.iap_kbm' / 'playwright-test-automation' / 'runs' / RUN
        self.assertTrue((run_dir / 'plan.yaml').is_file())
        self.assertTrue((run_dir / 'ledger.yaml').is_file())
        self.assertTrue((run_dir / 'gates.yaml').is_file())
        run_meta = (run_dir / 'run.yaml').read_text(encoding='utf-8')
        self.assertIn('shop-web', run_meta)
        self.assertIn('playwright-test-automation', run_meta)
        plan = (run_dir / 'plan.yaml').read_text(encoding='utf-8')
        self.assertIn('codebase/shop-web/e2e/docs/QFA.md', plan.replace('\\', '/'))
        self.assertNotIn('<aut>', plan)

    def test_init_rechaza_aut_invalido_sin_crear_run(self):
        r = wf(self.ws, 'init', '--aut', '../fuera', '--scenario', 'greenfield')
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.ws / '.iap_kbm').exists())

    def test_t01_no_arranca_sin_g0_aprobado(self):
        wf(self.ws, 'init', '--aut', 'shop-web', '--scenario', 'greenfield')
        r = wf(self.ws, 'start', '--task', 'T01', '--actor', 'human:ana')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('G0', r.stdout + r.stderr)

    def test_ciclo_t01_con_gates_y_check_sin_problemas(self):
        wf(self.ws, 'init', '--aut', 'shop-web', '--scenario', 'greenfield')
        ev = self.ws / 'ev.txt'
        ev.write_text('evidencia de prueba\n', encoding='utf-8')
        self.assertEqual(wf(self.ws, 'approve-gate', '--gate', 'G0', '--actor', 'human:ana', '--evidence', str(ev)).returncode, 0)
        self.assertEqual(wf(self.ws, 'start', '--task', 'T01', '--actor', 'human:ana').returncode, 0)
        self.assertEqual(wf(self.ws, 'review', '--task', 'T01', '--evidence', str(ev), '--actor', 'human:ana').returncode, 0)
        self.assertEqual(wf(self.ws, 'complete', '--task', 'T01', '--evidence', str(ev), '--actor', 'human:ana').returncode, 0)
        r = wf(self.ws, 'check')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('problems: []', r.stdout)

    def test_check_sin_salidas_fuera_de_codebase(self):
        wf(self.ws, 'init', '--aut', 'shop-web', '--scenario', 'greenfield')
        r = wf(self.ws, 'check')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
