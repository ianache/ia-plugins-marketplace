"""Run STD-RUN-001 del orquestador test-plan_design: init solo desde DSP en status: stable."""
import os, pathlib, subprocess, sys, tempfile, unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
WF = PLUGIN / 'skills' / 'test-plan_design-orchestrator' / 'scripts' / 'workflow.py'
RUN = 'RUN-20261229-001'


def wf(ws, *cmd):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    return subprocess.run([sys.executable, str(WF), *cmd, '--workspace', str(ws), '--run-id', RUN],
                          capture_output=True, env=env, encoding='utf-8', errors='replace')


class RunFlow(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)
        self.dsp = self.ws / 'DSP-001.md'

    def tearDown(self):
        self._tmp.cleanup()

    def escribir_dsp(self, status):
        self.dsp.write_text('---\nid: "DSP-001"\nstatus: %s\n---\nDSP de prueba\n' % status, encoding='utf-8')

    def init(self):
        return wf(self.ws, 'init', '--dsp-id', 'DSP-001', '--dsp-path', str(self.dsp), '--scenario', 'greenfield')

    def test_init_acepta_dsp_stable_y_salidas_bajo_testing(self):
        self.escribir_dsp('stable')
        r = self.init()
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = (self.ws / '.iap_kbm' / 'qa-test-plan-design' / 'runs' / RUN / 'plan.yaml').read_text(encoding='utf-8').replace('\\', '/')
        self.assertIn('testing/DSP-001/analysis/QFA.md', plan)
        self.assertIn('testing/DSP-001/data/pools/', plan)
        self.assertNotIn('<dsp>', plan)

    def test_init_rechaza_dsp_en_draft_sin_crear_run(self):
        self.escribir_dsp('draft')
        r = self.init()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('status: stable', r.stderr + r.stdout)
        self.assertFalse((self.ws / '.iap_kbm').exists())

    def test_init_rechaza_dsp_inexistente(self):
        r = wf(self.ws, 'init', '--dsp-id', 'DSP-001', '--dsp-path', str(self.ws / 'no.md'), '--scenario', 'greenfield')
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.ws / '.iap_kbm').exists())


if __name__ == '__main__':
    unittest.main()
