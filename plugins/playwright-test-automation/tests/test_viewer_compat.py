"""El visor de runs (plugins/scripts/run_viewer) lista y lee runs de playwright-test-automation sin cambios en el visor."""
import json, pathlib, subprocess, sys, tempfile, unittest, os

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
VIEWER = REPO / 'plugins' / 'scripts' / 'run_viewer'
WF = PLUGIN / 'scripts' / 'workflow.py'
RUN = 'RUN-20261229-004'
sys.path.insert(0, str(VIEWER))
import server  # noqa: E402


def wf(ws, *cmd):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    return subprocess.run([sys.executable, str(WF), *cmd, '--workspace', str(ws), '--run-id', RUN],
                          capture_output=True, env=env, encoding='utf-8', errors='replace')


class ViewerCompatTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = pathlib.Path(self._tmp.name)
        r = wf(self.ws, 'init', '--aut', 'demo-web', '--scenario', 'greenfield')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.run_dir = self.ws / '.iap_kbm' / 'playwright-test-automation' / 'runs' / RUN

    def tearDown(self):
        self._tmp.cleanup()

    def test_scan_lista_el_run_del_plugin(self):
        items = {i['key']: i for i in server.scan(self.ws)}
        key = 'playwright-test-automation/' + RUN
        self.assertIn(key, items)
        item = items[key]
        self.assertEqual(item['plugin'], 'playwright-test-automation')
        self.assertEqual(item['origin'], 'STD-RUN-001')
        self.assertEqual(item['scenario'], 'greenfield')

    def test_load_run_expone_aut_y_gates(self):
        model = server.load_run(self.run_dir, self.ws, 'playwright-test-automation')
        text = json.dumps(model, ensure_ascii=False, default=str)
        self.assertIn('demo-web', text)
        self.assertIn('G1', text)

    def test_run_con_pathmap_antiguo_no_rompe_el_listado(self):
        # Review Focus 4: un run con versión de pathmap distinta sigue listándose.
        import yaml
        f = self.run_dir / 'run.yaml'
        data = yaml.safe_load(f.read_text(encoding='utf-8'))
        data['pathmap_version'] = '0.0.1'
        f.write_text(yaml.safe_dump(data, allow_unicode=True), encoding='utf-8')
        items = {i['key'] for i in server.scan(self.ws)}
        self.assertIn('playwright-test-automation/' + RUN, items)


if __name__ == '__main__':
    unittest.main()
