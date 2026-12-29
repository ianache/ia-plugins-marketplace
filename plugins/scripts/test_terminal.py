import base64, json, pathlib, re, sys, tempfile, threading, time, unittest, urllib.error, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'run_viewer'))
import server  # noqa: E402
import terminal  # noqa: E402


def leer_hasta_fin(sid, limite=15.0):
    """Lee la salida de una sesión hasta que termina o se agota el tiempo. Devuelve (texto, último estado)."""
    s = terminal.get(sid); pos = 0; out = b''; fin = time.time() + limite
    while time.time() < fin:
        r = s.read_from(pos); out += base64.b64decode(r['data']); pos = r['pos']
        if not r['alive']: break
        time.sleep(0.05)
    return out.decode('utf-8', errors='replace'), r


class TestPtySession(unittest.TestCase):
    def tearDown(self): terminal.close_all()

    def test_salida_entrada_y_codigo_de_salida(self):
        script = 'import sys\nprint("listo", flush=True)\nlinea = sys.stdin.readline()\nprint("recibido:" + linea.strip(), flush=True)\n'
        sid = terminal.start([sys.executable, '-c', script], pathlib.Path(tempfile.gettempdir()))
        self.assertIsNotNone(sid)
        s = terminal.get(sid); pos = 0; out = ''
        fin = time.time() + 15
        while 'listo' not in out and time.time() < fin:
            r = s.read_from(pos); out += base64.b64decode(r['data']).decode('utf-8', 'replace'); pos = r['pos']; time.sleep(0.05)
        self.assertIn('listo', out)
        s.write('hola\r\n')
        out2, last = leer_hasta_fin(sid)
        self.assertIn('recibido:hola', out + out2)
        self.assertFalse(last['alive'])
        self.assertEqual(last['exit_code'], 0)

    def test_limite_de_sesiones_vivas(self):
        espera = 'import time\ntime.sleep(30)\n'
        ids = [terminal.start([sys.executable, '-c', espera], pathlib.Path(tempfile.gettempdir())) for _ in range(terminal.MAX_SESSIONS)]
        self.assertTrue(all(ids))
        self.assertIsNone(terminal.start([sys.executable, '-c', espera], pathlib.Path(tempfile.gettempdir())))
        self.assertTrue(terminal.close(ids[0]))
        self.assertIsNotNone(terminal.start([sys.executable, '-c', espera], pathlib.Path(tempfile.gettempdir())))

    def test_claude_bin_sin_claude_en_el_path(self):
        import shutil
        original = shutil.which
        try:
            shutil.which = lambda name: None
            self.assertIsNone(terminal.claude_bin())
        finally:
            shutil.which = original


class TestAutorizacionTerminal(unittest.TestCase):
    """El servidor solo atiende la terminal desde su propio Host/Origin y con el token de arranque."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.srv = server.make_server(cls.dir.name, port=0)
        cls.port = cls.srv.server_address[1]
        cls.token = server.TERM_TOKEN
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.dir.cleanup()

    def pedir(self, path, method='GET', body=None, headers=None):
        h = {'Content-Type': 'application/json', 'Host': '127.0.0.1:%d' % self.port}
        h.update(headers or {})
        r = urllib.request.Request('http://127.0.0.1:%d%s' % (self.port, path), data=json.dumps(body).encode() if body is not None else None, method=method, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp: return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode()

    def test_pagina_recibe_el_token(self):
        page = self.pedir('/')[1]
        self.assertIn("VIEWER_TOKEN = '%s'" % self.token, page)
        self.assertNotIn('__VIEWER_TOKEN__', page)

    def test_sin_token_o_con_token_malo_403(self):
        cuerpo = {'key': 'x', 'task': 'T01', 'confirm': True}
        self.assertEqual(self.pedir('/api/term/start', 'POST', cuerpo)[0], 403)
        self.assertEqual(self.pedir('/api/term/start', 'POST', cuerpo, {'X-Viewer-Token': 'malo'})[0], 403)

    def test_origen_o_host_ajenos_403(self):
        cuerpo = {'key': 'x', 'task': 'T01', 'confirm': True}
        cab = {'X-Viewer-Token': self.token}
        self.assertEqual(self.pedir('/api/term/start', 'POST', cuerpo, dict(cab, Origin='http://evil.example'))[0], 403)
        self.assertEqual(self.pedir('/api/term/start', 'POST', cuerpo, dict(cab, Host='evil.example:%d' % self.port))[0], 403)

    def test_inicio_exige_confirmacion(self):
        self.assertEqual(self.pedir('/api/term/start', 'POST', {'key': 'x', 'task': 'T01'}, {'X-Viewer-Token': self.token})[0], 400)


if __name__ == '__main__':
    unittest.main()
