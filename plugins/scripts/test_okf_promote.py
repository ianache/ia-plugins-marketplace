import pathlib, subprocess, sys, tempfile, time, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
ns = {}
exec(compile((pathlib.Path(__file__).resolve().parent / 'okf_promote_block.py').read_text(encoding='utf-8'), 'block', 'exec'), ns)
meta, setst, promote, demote, drift, collect, since = (ns[k] for k in ('okf_meta', 'okf_set_status', 'okf_promote', 'okf_demote', 'okf_drift', 'okf_collect', 'okf_since'))


def doc(d, name, fm, body='\nCuerpo\n'):
    p = d / name; p.write_text('---\n' + fm + '\n---\n' + body, encoding='utf-8'); return p


class Block(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name)
    def tearDown(self): self.t.cleanup()

    def test_set_status_replaces_and_preserves_rest(self):
        p = doc(self.d, 'a.md', 'type: RCP\nstatus: draft   # ciclo\ntitle: "X"')
        self.assertTrue(setst(p, 'stable'))
        self.assertEqual(p.read_text(encoding='utf-8'), '---\ntype: RCP\nstatus: stable   # ciclo\ntitle: "X"\n---\n\nCuerpo\n')
    def test_set_status_creates_key(self):
        p = doc(self.d, 'a.md', 'type: RCP'); setst(p, 'stable'); self.assertEqual(meta(p), ('RCP', 'stable'))
    def test_crlf_preserved(self):
        p = self.d / 'a.md'; p.write_bytes(b'---\r\ntype: RCP\r\nstatus: draft\r\n---\r\ncuerpo\r\n'); setst(p, 'stable')
        self.assertEqual(p.read_bytes(), b'---\r\ntype: RCP\r\nstatus: stable\r\n---\r\ncuerpo\r\n')
    def test_body_status_never_touched(self):
        p = doc(self.d, 'a.md', 'type: RCP\nstatus: draft', '\nstatus: draft\n'); setst(p, 'stable')
        self.assertTrue(p.read_text(encoding='utf-8').endswith('---\n\nstatus: draft\n'))
    def test_no_frontmatter(self):
        p = self.d / 'a.md'; p.write_text('sin frontmatter', encoding='utf-8')
        self.assertEqual(meta(p), (None, None)); self.assertFalse(setst(p, 'stable'))

    def test_collect_filters(self):
        doc(self.d, 'ok.md', 'type: RCP\nstatus: draft'); doc(self.d, 'noest.md', 'type: RCP')
        doc(self.d, 'stable.md', 'type: RCP\nstatus: stable'); doc(self.d, 'otro.md', 'type: US\nstatus: draft')
        (self.d / 'x.txt').write_text('no md', encoding='utf-8')
        self.assertEqual([f.name for f in collect([(self.d, 'RCP')])], ['noest.md', 'ok.md'])
    def test_collect_since(self):
        old = doc(self.d, 'old.md', 'type: RCP\nstatus: draft'); time.sleep(0.05)
        mark = time.time(); time.sleep(0.05); doc(self.d, 'new.md', 'type: RCP\nstatus: draft')
        self.assertEqual([f.name for f in collect([(self.d, 'RCP')], since=mark)], ['new.md'])

    def test_promote_demote_drift_cycle(self):
        p = doc(self.d, 'a.md', 'type: RCP\nstatus: draft'); recs = promote(self.d, [p])
        self.assertEqual(meta(p)[1], 'stable'); self.assertEqual(drift(self.d, recs), [])
        p.write_text(p.read_text(encoding='utf-8') + 'edición manual\n', encoding='utf-8')
        self.assertEqual(drift(self.d, recs), ['a.md'])
        self.assertEqual(demote(self.d, recs), ['a.md']); self.assertEqual(meta(p)[1], 'draft')
        self.assertEqual(demote(self.d, recs), [])  # idempotente
    def test_promote_nulls_x_condition_only_when_present(self):
        a = doc(self.d, 'a.md', 'type: T\nstatus: draft\nx-condition: READY   # nota')
        b = doc(self.d, 'b.md', 'type: T\nstatus: draft')
        c = doc(self.d, 'c.md', "type: T\nstatus: draft\nx-condition: 'REQUIRES_REVIEW'", body='\nx-condition: BLOCKED\n')
        recs = promote(self.d, [a, b, c])
        self.assertIn('status: stable\nx-condition: null   # nota\n', a.read_text(encoding='utf-8'))
        self.assertNotIn('x-condition', b.read_text(encoding='utf-8'))
        self.assertIn('x-condition: null\n---', c.read_text(encoding='utf-8')); self.assertTrue(c.read_text(encoding='utf-8').endswith('x-condition: BLOCKED\n'))
        self.assertEqual(recs[0]['sha256'], ns['okf_digest'](a))
        demote(self.d, recs); self.assertIn('x-condition: null', a.read_text(encoding='utf-8'))  # la restituye la skill productora, no el bloque

    def test_verified_keeps_digest_and_history(self):
        p = doc(self.d, 'a.md', 'type: SOL\nstatus: draft'); recs = promote(self.d, [p])
        ns['okf_add_verified'](p, {'by': 'human:ana', 'at': 't1', 'gate': 'G1', 'evidence': 'e1'})
        self.assertEqual(drift(self.d, recs), [])
        setst(p, 'draft'); promote(self.d, [p])
        ns['okf_add_verified'](p, {'by': 'human:luis', 'at': 't2', 'gate': 'G1', 'evidence': 'e2'})
        text = p.read_text(encoding='utf-8')
        self.assertEqual(text.count('verified:'), 1); self.assertIn('human:ana', text); self.assertIn('human:luis', text)
        p.write_text(p.read_text(encoding='utf-8').replace('Cuerpo', 'Otro'), encoding='utf-8')
        self.assertEqual(drift(self.d, recs), ['a.md'])

    def test_drift_missing_file(self):
        p = doc(self.d, 'a.md', 'type: RCP'); recs = promote(self.d, [p]); p.unlink(); self.assertEqual(drift(self.d, recs), ['a.md'])
    def test_since_iso(self):
        self.assertIsNone(since([])); self.assertAlmostEqual(since(['2026-11-28T00:00:00+00:00']), 1795824000 - 2, delta=1)


class Sync(unittest.TestCase):
    def test_scripts_in_sync(self):
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / 'sync_promote.py'), '--check'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
