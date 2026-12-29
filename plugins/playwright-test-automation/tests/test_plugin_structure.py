"""Estructura del plugin y cumplimiento de STD-OKF-001 (copia idéntica al maestro, versiones coherentes)."""
import hashlib, json, pathlib, re, unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
PLUGINS = PLUGIN.parent
REPO = PLUGINS.parent
SKILLS = ['playwright-test-automation-orchestrator', 'playwright-context-impact-analyzer', 'playwright-automation-designer',
          'playwright-test-data-manager', 'playwright-test-case-automator', 'playwright-automation-reviewer',
          'playwright-test-executor']


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class PluginStructureTests(unittest.TestCase):
    def test_manifiestos_y_versiones_coherentes(self):
        claude = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        codex = json.loads((PLUGIN / '.codex-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(claude['name'], 'playwright-test-automation')
        self.assertEqual(claude['version'], codex['version'])
        changelog = (PLUGIN / 'CHANGELOG.md').read_text(encoding='utf-8')
        self.assertIn('[' + claude['version'] + ']', changelog)

    def test_skills_con_metadata_version_y_contrato(self):
        for s in SKILLS:
            f = PLUGIN / 'skills' / s / 'SKILL.md'
            self.assertTrue(f.is_file(), s)
            text = f.read_text(encoding='utf-8')
            self.assertRegex(text, r'metadata:\n  version: \d+\.\d+\.\d+', s)
            self.assertIn('## Entrada (contrato)', text, s) if s != SKILLS[0] else None
            self.assertIn('## Salida (contrato)', text, s) if s != SKILLS[0] else None

    def test_copia_std_okf_identica_al_maestro(self):
        master = sorted(PLUGINS.glob('STD-OKF-001-v*.md'))
        self.assertEqual(len(master), 1)
        copy = PLUGIN / 'standards' / master[0].name
        self.assertTrue(copy.is_file())
        self.assertEqual(sha(copy), sha(master[0]))

    def test_tipos_okf_registrados_en_el_estandar(self):
        std = next(PLUGINS.glob('STD-OKF-001-v*.md')).read_text(encoding='utf-8')
        pathmap = json.loads((PLUGIN / 'assets' / 'pathmap.json').read_text(encoding='utf-8'))
        for typ in pathmap['document_types']:
            self.assertRegex(std, r'\|\s*`?' + re.escape(typ) + r'`?\s*\|', typ)

    def test_catalogos_del_marketplace_incluyen_el_plugin(self):
        claude = json.loads((REPO / '.claude-plugin' / 'marketplace.json').read_text(encoding='utf-8'))
        names = [p['name'] for p in claude['plugins']]
        self.assertIn('playwright-test-automation', names)


if __name__ == '__main__':
    unittest.main()
