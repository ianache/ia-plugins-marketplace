"""Pruebas del visor de base de conocimientos (run_viewer/kb.py) y sus rutas HTTP."""
import json, pathlib, sys, tempfile, threading, unittest, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'run_viewer'))
import kb  # noqa: E402
import server  # noqa: E402


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


class TestKb(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.tmp.name)
        _write(self.ws / 'design/ideation/r1/opportunity.md',
               '---\ntitle: Oportunidad A\ntags: [sol, ideation]\nfecha: 2026-12-05\n---\n# Cuerpo\n\nTexto **negrita**.\n')
        _write(self.ws / 'business/glosario.md', 'Sin frontmatter.\n\n# Glosario\n')
        _write(self.ws / 'roto.md', '---\ntitle: [sin cerrar\n---\nCuerpo\n')
        _write(self.ws / 'sin-cierre.md', '---\ntitle: x\nSin cierre\n')
        _write(self.ws / '.iap_kbm/solution-ideation/runs/r1/oculto.md', '# oculto')
        _write(self.ws / 'notas.txt', 'no es markdown')

    def tearDown(self):
        self.tmp.cleanup()

    def test_frontmatter_se_parsea_a_mapa(self):
        meta, body, err = kb.split_frontmatter('---\ntitle: T\ntags: [a, b]\n---\n# H\n')
        self.assertIsNone(err); self.assertEqual(meta['title'], 'T'); self.assertEqual(meta['tags'], ['a', 'b']); self.assertEqual(body, '# H\n')

    def test_sin_frontmatter_y_yaml_roto(self):
        self.assertEqual(kb.split_frontmatter('# solo')[0], {})
        meta, body, err = kb.split_frontmatter('---\ntitle: [x\n---\ncuerpo\n')
        self.assertEqual(meta, {}); self.assertIn('YAML', err); self.assertEqual(body, 'cuerpo\n')
        self.assertIn('sin cierre', kb.split_frontmatter('---\nx: 1\n')[2])

    def test_listado_solo_md_visibles(self):
        paths = [d['path'] for d in kb.list_docs(self.ws)]
        self.assertIn('design/ideation/r1/opportunity.md', paths)
        self.assertIn('business/glosario.md', paths)
        self.assertFalse(any('.iap_kbm' in p or p.endswith('.txt') for p in paths))
        titles = {d['path']: d['title'] for d in kb.list_docs(self.ws)}
        self.assertEqual(titles['design/ideation/r1/opportunity.md'], 'Oportunidad A')
        self.assertEqual(titles['business/glosario.md'], 'Glosario')

    def test_lectura_devuelve_frontmatter_y_cuerpo(self):
        data, code = kb.read_doc(self.ws, 'design/ideation/r1/opportunity.md')
        self.assertEqual(code, 200); self.assertEqual(data['frontmatter']['fecha'], '2026-12-05')
        self.assertEqual(data['title'], 'Oportunidad A'); self.assertIn('**negrita**', data['body'])

    def test_rutas_fuera_del_workspace_se_rechazan(self):
        for rel in ['../secreto.md', 'design/../../secreto.md', '/etc/passwd.md', 'C:/x.md', '.git/config.md', 'design/.oculto.md', 'notas.txt', '', 'a\x00.md']:
            self.assertIn(kb.read_doc(self.ws, rel)[1], (400, 404), rel)

    def test_archivo_inexistente_404_y_yaml_roto_no_tumba(self):
        self.assertEqual(kb.read_doc(self.ws, 'no-existe.md')[1], 404)
        self.assertEqual(kb.read_doc(self.ws, '.iap_kbm/solution-ideation/runs/r1/oculto.md')[1], 200)
        data, code = kb.read_doc(self.ws, 'roto.md')
        self.assertEqual(code, 200); self.assertIn('YAML', data['frontmatter_error'])


class TestEnlacesAlVisor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.tmp.name)
        _write(self.ws / 'design/ideation/r1/propuesta.md', '# P\n')
        _write(self.ws / 'design/ideation/r1/datos.csv', 'a,b\n')
        self.run = self.ws / '.iap_kbm/solution-ideation/runs/r1'
        _write(self.run / 'tasks/T01/evidence/nota.md', '# nota\n')

    def tearDown(self):
        self.tmp.cleanup()

    def test_md_visible_del_workspace_tiene_enlace(self):
        self.assertEqual(server._kb_rel('design/ideation/r1/propuesta.md', self.run, self.ws), 'design/ideation/r1/propuesta.md')

    def test_sin_enlace_si_no_es_md_oculto_ni_fuera(self):
        self.assertIsNone(server._kb_rel('design/ideation/r1/datos.csv', self.run, self.ws))
        self.assertEqual(server._kb_rel('tasks/T01/evidence/nota.md', self.run, self.ws), '.iap_kbm/solution-ideation/runs/r1/tasks/T01/evidence/nota.md')
        self.assertIsNone(server._kb_rel('../../../../fuera.md', self.run, self.ws))
        self.assertIsNone(server._kb_rel('no-existe.md', self.run, self.ws))

    def test_propuesta_marca_referencias(self):
        pr = server._proposal({'result': 'READY', 'evidence_refs': ['design/ideation/r1/propuesta.md', 'x.csv']}, self.run, self.ws)
        self.assertEqual(pr['refs'][0], {'path': 'design/ideation/r1/propuesta.md', 'kb': 'design/ideation/r1/propuesta.md'})
        self.assertIsNone(pr['refs'][1]['kb'])


class TestRegistroDeSesion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.home = pathlib.Path(self.tmp.name)
        self.sid = 'abcdef12-3456-7890-abcd-ef1234567890'
        proj = self.home / '.claude' / 'projects' / 'demo'
        proj.mkdir(parents=True)
        lines = [
            {'type': 'user', 'timestamp': 't1', 'message': {'role': 'user', 'content': 'Ejecuta T02'}},
            {'type': 'assistant', 'timestamp': 't2', 'message': {'role': 'assistant', 'content': [
                {'type': 'thinking', 'thinking': 'secreto interno'}, {'type': 'text', 'text': 'Voy a leer el skill.'},
                {'type': 'tool_use', 'name': 'Read', 'input': {'file_path': 'a.md'}}]}},
            {'type': 'user', 'timestamp': 't3', 'message': {'role': 'user', 'content': [
                {'type': 'tool_result', 'content': [{'type': 'text', 'text': 'contenido del archivo'}]}]}},
            {'type': 'system', 'message': {'content': 'ruido'}},
        ]
        (proj / (self.sid + '.jsonl')).write_text(chr(10).join(json.dumps(x) for x in lines), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def test_log_muestra_texto_y_herramientas_sin_razonamiento(self):
        from unittest import mock
        with mock.patch.object(pathlib.Path, 'home', return_value=self.home):
            data, code = server.session_log(self.sid)
        self.assertEqual(code, 200)
        kinds = [(i['role'], i['kind']) for i in data['items']]
        self.assertEqual(kinds, [('user', 'text'), ('assistant', 'text'), ('assistant', 'tool'), ('user', 'result')])
        self.assertFalse(any('secreto interno' in i['text'] for i in data['items']))
        self.assertIn('contenido del archivo', data['items'][-1]['text'])

    def test_sesion_invalida_o_inexistente(self):
        from unittest import mock
        with mock.patch.object(pathlib.Path, 'home', return_value=self.home):
            self.assertEqual(server.session_log('no-existe-0000')[1], 404)
            self.assertEqual(server.session_log('../../etc')[1], 404)
            self.assertIsNone(server.session_file('x/../y'))


class TestGrafo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.tmp.name)
        _write(self.ws / 'design/a.md', '---\nid: SOL-A\ntitle: Documento A con un título muy largo\nstatus: draft\nversion: 0.2.0\nsources:\n  - resource: design/b.md\n  - resource: design/falta.md\n---\n# A\n')
        _write(self.ws / 'design/b.md', '---\nid: SOL-B\ntitle: B\nstate: approved\nversion: 1.0.0\nsources:\n  - resource: design/c.md\n---\n# B\n')
        _write(self.ws / 'design/c.md', '---\nid: SOL-C\ntitle: C\n---\n# C\n')
        _write(self.ws / 'design/d.md', '---\nid: SOL-D\ntitle: D\nsources:\n  - SOL-A\n---\n# D\n')

    def tearDown(self):
        self.tmp.cleanup()

    def test_fuentes_y_usos_por_nivel(self):
        g, code = kb.graph(self.ws, 'design/a.md')
        self.assertEqual(code, 200)
        niveles = {n['path']: n['level'] for n in g['nodes']}
        self.assertEqual(niveles, {'design/a.md': 0, 'design/b.md': -1, 'design/c.md': -2, 'design/falta.md': -1, 'design/d.md': 1})
        a = next(n for n in g['nodes'] if n['path'] == 'design/b.md')
        self.assertEqual((a['id'], a['state'], a['version'], a['exists']), ('SOL-B', 'approved', '1.0.0', True))
        self.assertFalse(next(n for n in g['nodes'] if n['path'] == 'design/falta.md')['exists'])
        self.assertIn({'from': 'design/a.md', 'to': 'design/d.md'}, g['edges'])
        self.assertIn({'from': 'design/b.md', 'to': 'design/a.md'}, g['edges'])

    def test_estado_usa_status_si_no_hay_state(self):
        g, _ = kb.graph(self.ws, 'design/a.md')
        self.assertEqual(next(n for n in g['nodes'] if n['path'] == 'design/a.md')['state'], 'draft')

    def test_documento_no_encontrado_y_ruta_no_visible(self):
        self.assertEqual(kb.graph(self.ws, 'design/nada.md')[1], 404)
        self.assertEqual(kb.graph(self.ws, '../secreto.md')[1], 404)


class TestKbHttp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.ws = pathlib.Path(self.tmp.name)
        _write(self.ws / 'doc.md', '---\ntitle: Doc\n---\n# Doc\n')
        self.srv = server.make_server(self.ws, '127.0.0.1', 0)
        self.base = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close(); self.tmp.cleanup()

    def get(self, url):
        try:
            with urllib.request.urlopen(self.base + url) as r: return r.status, r.read().decode('utf-8')
        except urllib.error.HTTPError as exc: return exc.code, exc.read().decode('utf-8')

    def test_rutas_kb(self):
        self.assertEqual(self.get('/kb')[0], 200)
        self.assertIn('doc.md', self.get('/api/kb')[1])
        status, body = self.get('/api/kb/file?path=' + urllib.parse.quote('doc.md'))
        self.assertEqual(status, 200); self.assertEqual(json.loads(body)['title'], 'Doc')
        self.assertEqual(self.get('/api/kb/file?path=' + urllib.parse.quote('../x.md'))[0], 400)


if __name__ == '__main__':
    unittest.main()
