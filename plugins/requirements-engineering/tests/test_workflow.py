import importlib.util, pathlib, unittest
P = pathlib.Path(__file__).resolve().parents[1] / 'scripts' / 'workflow.py'
s = importlib.util.spec_from_file_location('wf', P); wf = importlib.util.module_from_spec(s); s.loader.exec_module(wf)


class A:
    def __init__(self, **k): self.__dict__.update(k)


def plan(sc, just=None): return wf.build_plan(A(scenario=sc, justification=just, run_id='RUN-1'))


class WorkflowTests(unittest.TestCase):
    """El ciclo completo (YAML, evidencias, promoción, reapertura, migración) lo cubre plugins/scripts/test_family_a.py."""

    def test_g2_is_a_human_gate_without_task(self):
        p = plan('greenfield')
        self.assertEqual([t['gate'] for t in p['tasks']], ['G1', 'G3', 'G4', 'G5', 'G6'])
        self.assertNotIn('af-business-rules-modeler', [t['skill'] for t in p['tasks']])
        self.assertEqual(next(t for t in p['tasks'] if t['gate'] == 'G3')['requires_gates'], ['G2'])

    def test_impact_only_needs_justification_and_skips_g3_g4(self):
        with self.assertRaises(SystemExit): plan('impact-only')
        p = plan('impact-only', 'análisis aislado')
        self.assertEqual([t['gate'] for t in p['tasks']], ['G1', 'G5', 'G6'])
        self.assertEqual(next(t for t in p['tasks'] if t['gate'] == 'G5')['requires_gates'], ['G2'])
        self.assertEqual([g['id'] for g in p['gates'] if 'omitted' in g], ['G3', 'G4'])

    def test_outputs_have_pathmap_location(self):
        for t in plan('greenfield')['tasks']:
            for o in t['outputs']: self.assertTrue(o['path'], o['type'])


if __name__ == '__main__':
    unittest.main()
