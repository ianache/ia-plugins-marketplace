"""Las automatizaciones y documentos del AUT quedan bajo codebase/<AUT>/ (y nunca fuera)."""
import importlib.util, pathlib, types, unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('pw_workflow', PLUGIN / 'scripts' / 'workflow.py')
wf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wf)


def args(aut, **kw):
    base = dict(aut=aut, component='web-app', sprint_ssp=None, scenario='greenfield')
    base.update(kw)
    return types.SimpleNamespace(**base)


class CodebaseLocationTests(unittest.TestCase):
    def test_todas_las_salidas_cuelgan_de_codebase_aut(self):
        plan = wf.build_plan(args('shop-web'))
        self.assertEqual(len(plan['tasks']), 6)
        for t in plan['tasks']:
            for o in t['outputs']:
                self.assertTrue(o['path'].startswith('codebase/shop-web/'), o)

    def test_codigo_playwright_bajo_e2e_del_aut(self):
        plan = wf.build_plan(args('shop-web'))
        t04 = next(t for t in plan['tasks'] if t['id'] == 'T04')
        code = [o['path'] for o in t04['outputs'] if o['type'] == 'PLAYWRIGHT-CODE']
        self.assertEqual(len(code), 3)
        for p in code:
            self.assertTrue(p.startswith('codebase/shop-web/e2e/'), p)

    def test_aut_invalido_se_rechaza(self):
        for bad in ['../otra', 'Shop', 'con espacio', '', 'a/b', '..']:
            with self.subTest(aut=bad), self.assertRaises(SystemExit):
                wf.build_plan(args(bad))

    def test_check_detecta_salida_fuera_del_aut(self):
        plan = wf.build_plan(args('shop-web'))
        plan['tasks'][0]['outputs'].append({'type': 'QFA', 'path': 'codebase/otro/e2e/docs/QFA.md'})
        run = types.SimpleNamespace(run={'meta': {'aut': 'shop-web'}, 'pathmap_version': wf.PATHMAP_VERSION},
                                    plan=plan, ws=PLUGIN)
        errors = wf.check_extra(run)
        self.assertTrue(any('fuera de codebase/shop-web/' in e for e in errors), errors)

    def test_check_detecta_traversal(self):
        plan = wf.build_plan(args('shop-web'))
        plan['tasks'][1]['outputs'].append({'type': 'X', 'path': 'codebase/shop-web/../../secreto.md'})
        run = types.SimpleNamespace(run={'meta': {'aut': 'shop-web'}, 'pathmap_version': wf.PATHMAP_VERSION},
                                    plan=plan, ws=PLUGIN)
        self.assertTrue(any('..' in e or 'fuera' in e for e in wf.check_extra(run)))

    def test_pathmap_sin_rutas_fuera_de_codebase(self):
        pm = (PLUGIN / 'assets' / 'pathmap.json').read_text(encoding='utf-8')
        for key, value in wf._PM['document_types'].items():
            self.assertTrue(value.startswith('codebase/<aut>/'), (key, value))
        self.assertTrue(wf._PM['artifact_routing']['e2e_root'].startswith('codebase/<aut>/'))


if __name__ == '__main__':
    unittest.main()
