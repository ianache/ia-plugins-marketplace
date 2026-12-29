"""Ciclo real del run (G0 → T06) con ejecución de Playwright contra el AUT de prueba demo-web."""
import hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
WF = PLUGIN / 'scripts' / 'workflow.py'
FIXTURE = REPO / 'testing' / 'playwright-test-automation' / 'aut-demo' / 'codebase' / 'demo-web'
RUN = 'RUN-20261229-003'
TASKS = ['T01', 'T02', 'T03', 'T04', 'T05', 'T06']


def wf(ws, *cmd):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    return subprocess.run([sys.executable, str(WF), *cmd, '--workspace', str(ws), '--run-id', RUN],
                          capture_output=True, env=env, encoding='utf-8', errors='replace')


def have_node():
    return shutil.which('npx') is not None and FIXTURE.joinpath('index.html').is_file()


@unittest.skipUnless(have_node(), 'Node/npx o la fixture demo-web no están disponibles')
class RealExecutionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _ok(self, r):
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_evidencia_alterada_se_detecta_en_check(self):
        self._ok(wf(self.ws, 'init', '--aut', 'demo-web', '--scenario', 'greenfield'))
        ev = self.ws / 'evidence' / 'ev.txt'
        ev.parent.mkdir(parents=True)
        ev.write_text('original\n', encoding='utf-8')
        self._ok(wf(self.ws, 'approve-gate', '--gate', 'G0', '--actor', 'human:tester', '--evidence', str(ev)))
        self._ok(wf(self.ws, 'start', '--task', 'T01', '--actor', 'human:tester'))
        self._ok(wf(self.ws, 'review', '--task', 'T01', '--evidence', str(ev), '--actor', 'human:tester'))
        self._ok(wf(self.ws, 'complete', '--task', 'T01', '--evidence', str(ev), '--actor', 'human:tester'))
        run_dir = self.ws / '.iap_kbm' / 'playwright-test-automation' / 'runs' / RUN
        import yaml
        ledger = yaml.safe_load((run_dir / 'ledger.yaml').read_text(encoding='utf-8'))
        stored = run_dir / ledger['tasks']['T01']['evidence'][0]['path']
        stored.write_text('alterada\n', encoding='utf-8')
        r = wf(self.ws, 'check')
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn('evidencia alterada', r.stdout + r.stderr)

    def test_ciclo_con_ejecucion_real(self):
        self._ok(wf(self.ws, 'init', '--aut', 'demo-web', '--scenario', 'greenfield'))
        # El AUT vive en el workspace, bajo codebase/demo-web (solo fuentes, sin node_modules).
        dst = self.ws / 'codebase' / 'demo-web'
        shutil.copytree(FIXTURE, dst, ignore=shutil.ignore_patterns('node_modules', 'test-results', 'package-lock.json'))
        ev = self.ws / 'evidence' / 'ev.txt'
        ev.parent.mkdir(parents=True)
        ev.write_text('evidencia de gate\n', encoding='utf-8')
        self._ok(wf(self.ws, 'approve-gate', '--gate', 'G0', '--actor', 'human:tester', '--evidence', str(ev)))
        for task in TASKS:
            self._ok(wf(self.ws, 'start', '--task', task, '--actor', 'human:tester'))
            if task == 'T06':
                report = ev.parent / 'playwright-report.json'
                env = dict(os.environ, PLAYWRIGHT_JSON_OUTPUT_NAME=str(report))
                run = subprocess.run(['npx', 'playwright', 'test', '--config', 'e2e/playwright.config.ts',
                                      '--reporter=json'], cwd=str(FIXTURE), env=env,
                                     capture_output=True, encoding='utf-8', errors='replace', shell=True)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                data = json.loads(report.read_text(encoding='utf-8'))
                self.assertEqual(data['stats']['unexpected'], 0)
                evidence = report
            else:
                evidence = ev
            self._ok(wf(self.ws, 'review', '--task', task, '--evidence', str(evidence), '--actor', 'human:tester'))
            self._ok(wf(self.ws, 'complete', '--task', task, '--evidence', str(evidence), '--actor', 'human:tester'))
            gate = 'G%d' % (TASKS.index(task) + 1)
            self._ok(wf(self.ws, 'approve-gate', '--gate', gate, '--actor', 'human:tester', '--evidence', str(ev)))
        r = wf(self.ws, 'check')
        self._ok(r)
        self.assertIn('problems: []', r.stdout)
        ledger = (self.ws / '.iap_kbm' / 'playwright-test-automation' / 'runs' / RUN / 'ledger.yaml').read_text(encoding='utf-8')
        self.assertIn('sha256', ledger)
        digest = hashlib.sha256(report.read_bytes()).hexdigest()
        self.assertIn(digest, ledger)


if __name__ == '__main__':
    unittest.main()
