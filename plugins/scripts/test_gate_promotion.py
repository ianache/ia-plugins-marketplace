"""Prueba de integración: aprobar un gate promueve sus artefactos a `status: stable`; reabrir o editar los devuelve a `draft`.

Recorre el ciclo real de cada workflow.py de las familias YAML/JSON restantes (init → tareas → approve-gate → reopen/edición → reaprobación).
"""
import importlib.util, json, os, pathlib, subprocess, sys, tempfile, time, unittest

PLUGINS = pathlib.Path(__file__).resolve().parent.parent
PLUGINS_ROOT = PLUGINS


def fm(p): return p.read_text(encoding='utf-8').split('---')[1]


class MobileCycle(unittest.TestCase):
    """mobile-application-design: state.json con gates en diccionario; entregables según `output_files` del pathmap."""
    S = 'mobile-application-design/scripts/workflow.py'

    def cli(self, *a, ok=True):
        r = subprocess.run([sys.executable, str(PLUGINS / self.S), *map(str, a)], capture_output=True, text=True, cwd=self.ws)
        if ok: self.assertEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout + r.stderr)
        return r

    def test_cycle(self):
        import yaml
        self.ws = pathlib.Path(tempfile.mkdtemp()).resolve(); self.addCleanup(lambda: __import__('shutil').rmtree(self.ws, ignore_errors=True))
        pm = json.loads((PLUGINS / 'mobile-application-design/assets/pathmap.json').read_text(encoding='utf-8'))
        base = ['--workspace', self.ws, '--run-id', 'r1']; ev = self.ws / 'e.md'; ev.write_text('ok', encoding='utf-8')
        self.cli('init', *base, '--scenario', 'greenfield')
        op = self.ws / pm['orchestrator_root'].strip('/') / 'r1'; design = self.ws / pm['deliverable_root'].format(run_id='r1').strip('/')
        (op / 'scope-manifest.yaml').write_text(yaml.safe_dump({'sources': ['DSP-1'], 'missing_sources': []}), encoding='utf-8')
        self.cli('approve', *base, '--gate', 'G0', '--actor', 'human:t', '--evidence', ev)
        st = lambda: json.loads((op / 'state.json').read_text(encoding='utf-8')); made = {}
        for t in st()['tasks']:
            self.cli('start', *base, '--task', t['skill'])
            for rel, sk in pm['output_files'].items():
                if sk == t['skill']:
                    f = design / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text('---\ntype: MOB\nstatus: draft\n---\n\ncuerpo\n', encoding='utf-8'); made.setdefault(t['gate'], []).append(f)
            evf = design / (t['skill'] + '-evidence.txt'); evf.write_text('ok', encoding='utf-8')
            self.cli('complete', *base, '--task', t['skill'], '--evidence', evf)
            self.cli('approve-gate', *base, '--gate', t['gate'], '--actor', 'human:t', '--evidence', ev)
        gs = [g for g in made]; self.assertTrue(len(gs) >= 2)
        for fs in made.values():
            for f in fs: self.assertIn('status: stable', fm(f), f.name)
        self.cli('reopen-gate', *base, '--gate', gs[0], '--actor', 'human:t', '--reason', 'cambio')
        for f in made[gs[0]]: self.assertIn('status: draft', fm(f))
        for f in made[gs[-1]]: self.assertIn('status: stable', fm(f))
        self.assertEqual(st()['gates'][gs[-1]]['at_risk']['because'], gs[0]); self.assertIn(gs[-1], json.loads(self.cli('check', *base).stdout)['gates_at_risk'])
        self.assertNotEqual(self.cli('reopen-gate', *base, '--gate', gs[-1], '--actor', 'a:x', '--reason', 'r', ok=False).returncode, 0)
        self.cli('approve', *base, '--gate', gs[0], '--actor', 'human:t', '--evidence', ev)
        f = made[gs[0]][0]; f.write_text(f.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        self.assertIn('reabierto por edición', self.cli('check', *base).stderr); self.assertIn('status: draft', fm(f))
        self.cli('approve', *base, '--gate', gs[0], '--actor', 'human:t', '--evidence', ev)
        sk = st()['tasks'][0]['skill']; self.cli('reopen-task', *base, '--task', sk, '--actor', 'human:t', '--reason', 'rehacer')
        self.assertEqual(st()['tasks'][0]['status'], 'pending'); self.assertEqual(st()['gates'][gs[0]]['status'], 'pending_human_review'); self.assertIn('status: draft', fm(f))
        self.assertIn('at_risk', st()['tasks'][1])


class UxUiCycle(unittest.TestCase):
    """ux-ui-design: gates G0..G6 en diccionario y tareas por skill; entregables según `output_files` del pathmap."""
    S = 'ux-ui-design/scripts/workflow.py'

    def cli(self, *a, ok=True):
        r = subprocess.run([sys.executable, str(PLUGINS / self.S), *map(str, a)], capture_output=True, text=True, cwd=self.ws)
        if ok: self.assertEqual(r.returncode, 0, ' '.join(map(str, a)) + '\n' + r.stdout + r.stderr)
        return r

    def test_cycle(self):
        import yaml
        self.ws = pathlib.Path(tempfile.mkdtemp()).resolve(); self.addCleanup(lambda: __import__('shutil').rmtree(self.ws, ignore_errors=True))
        pm = json.loads((PLUGINS / 'ux-ui-design/assets/pathmap.json').read_text(encoding='utf-8'))
        base = ['--workspace', self.ws, '--run-id', 'r1']; ev = self.ws / 'e.md'; ev.write_text('ok', encoding='utf-8')
        self.cli('init', *base)
        op = self.ws / pm['orchestrator_root'].strip('/') / 'r1'; design = self.ws / pm['deliverable_root'].format(run_id='r1').strip('/')
        (op / 'scope-manifest.yaml').write_text(yaml.safe_dump({'sources': ['DSP-1'], 'missing_sources': []}), encoding='utf-8')
        self.cli('approve', *base, '--gate', 'G0', '--actor', 'human:t', '--evidence', ev)
        st = lambda: json.loads((op / 'state.json').read_text(encoding='utf-8')); gr = lambda: json.loads((op / 'gate-register.json').read_text(encoding='utf-8'))
        spec = importlib.util.spec_from_file_location('wf', PLUGINS / self.S); wf = importlib.util.module_from_spec(spec); spec.loader.exec_module(wf)
        made = {}
        for sk in wf.SKILLS:
            self.cli('start', *base, '--task', sk)
            for rel, s in pm['output_files'].items():
                if s == sk:
                    f = design / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text('---\ntype: UXD\nstatus: draft\n---\n\ncuerpo\n', encoding='utf-8'); made.setdefault(wf.GATES[sk], []).append(f)
            evf = design / (sk + '-evidence.txt'); evf.write_text('ok', encoding='utf-8')
            self.cli('complete', *base, '--task', sk, '--evidence', evf); self.cli('approve-gate', *base, '--gate', wf.GATES[sk], '--actor', 'human:t', '--evidence', ev)
        gs = list(made)
        for fs in made.values():
            for f in fs: self.assertIn('status: stable', fm(f), f.name)
        self.cli('reopen-gate', *base, '--gate', 'G2', '--actor', 'human:t', '--reason', 'cambio')
        for f in made['G2']: self.assertIn('status: draft', fm(f))
        for f in made['G6']: self.assertIn('status: stable', fm(f))
        self.assertEqual(gr()['G6']['at_risk']['because'], 'G2'); self.assertIn('G6', json.loads(self.cli('check', *base).stdout)['gates_at_risk'])
        self.assertNotEqual(self.cli('reopen-gate', *base, '--gate', 'G6', '--actor', 'a:x', '--reason', 'r', ok=False).returncode, 0)
        self.cli('accept-risk', *base, '--gate', 'G6', '--actor', 'human:t', '--reason', 'sin efecto'); self.assertNotIn('at_risk', gr()['G6'])
        self.cli('approve', *base, '--gate', 'G2', '--actor', 'human:t', '--evidence', ev)
        f = made['G2'][0]; f.write_text(f.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        self.assertIn('reabierto por edición', self.cli('check', *base).stderr); self.assertIn('status: draft', fm(f)); self.assertEqual(gr()['G2']['status'], 'pending')
        self.cli('approve', *base, '--gate', 'G2', '--actor', 'human:t', '--evidence', ev)
        self.cli('reopen-task', *base, '--task', 'ui-screen-specification-designer', '--actor', 'human:t', '--reason', 'rehacer')
        self.assertEqual(st()['tasks']['ui-screen-specification-designer']['status'], 'pending'); self.assertEqual(gr()['G2']['status'], 'pending'); self.assertIn('status: draft', fm(f))
        self.assertIn('at_risk', st()['tasks']['ui-atomic-design-system-designer'])


class InfraCycle(unittest.TestCase):
    """infra-architecture-design: plan.json; los archivos del gate son la evidencia de sus tareas `after`; COMPLETED es terminal (sin reopen-task)."""
    S = 'infra-architecture-design/skills/infrastructure-orchestrator/scripts/workflow.py'

    def test_cycle(self):
        spec = importlib.util.spec_from_file_location('wfi', PLUGINS / self.S); wf = importlib.util.module_from_spec(spec); spec.loader.exec_module(wf)
        d = pathlib.Path(tempfile.mkdtemp()).resolve(); self.addCleanup(lambda: __import__('shutil').rmtree(d, ignore_errors=True))
        p = d / 'plan.json'; wf.create(p, 'greenfield'); plan = wf.load(p)
        sha = lambda f: __import__('hashlib').sha256(f.read_bytes()).hexdigest()
        gates = list(plan['gates']); g1 = gates[0]; after = plan['gates'][g1]['after']
        files = []
        for tid in after:
            f = d / (tid + '.md'); f.write_text('---\ntype: topology\nstatus: draft\n---\n\ncuerpo\n', encoding='utf-8'); files.append(f)
            wf.refresh(p); wf.update(p, tid, 'IN_PROGRESS', execution_id='x'); wf.update(p, tid, 'IN_REVIEW', execution_id='x')
            wf.update(p, tid, 'COMPLETED', execution_id='x', evidence=[{'path': str(f), 'sha256': sha(f)}])
        other = d / 'ajeno.md'; other.write_text('---\ntype: topology\nstatus: draft\n---\n\nx\n', encoding='utf-8')
        with self.assertRaises(ValueError): wf.approve_gate(p, g1, 'agent:x', 'MR')
        wf.approve_gate(p, g1, 'human:t', 'MR-1')
        for f in files: self.assertIn('status: stable', fm(f))
        self.assertIn('status: draft', fm(other))
        pl = wf.load(p); self.assertEqual(len(pl['gates'][g1]['artifacts']), len(files))
        for tid, f in zip(after, files): self.assertEqual(pl['tasks'][tid]['evidence'][0]['sha256'], sha(f))
        with self.assertRaises(ValueError): wf.reopen_gate(p, g1, 'agent:x', 'r')
        pl, n = wf.reopen_gate(p, g1, 'human:t', 'cambio'); self.assertEqual(n, len(files)); self.assertEqual(pl['gates'][g1]['status'], 'PENDING')
        for f in files: self.assertIn('status: draft', fm(f))
        wf.approve_gate(p, g1, 'human:t', 'MR-2')
        f = files[0]; f.write_text(f.read_text(encoding='utf-8') + 'edición\n', encoding='utf-8')
        wf._sweep(p); self.assertEqual(wf.load(p)['gates'][g1]['status'], 'PENDING'); self.assertIn('status: draft', fm(f))


if __name__ == '__main__':
    unittest.main()
