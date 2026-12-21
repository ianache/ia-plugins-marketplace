import tempfile
import unittest
from pathlib import Path

import check_owners as co

REG = """registry_version: "1.0.0"
teams:
  team:architecture: {name: Arq, roles: [arquitecto], access_profile: arquitectura, aliases: [team:web-architecture]}
"""


def doc(owner):
    return f'---\ntype: ADR\ntitle: X\nowner: {owner}\n---\n# X\n'


class CheckOwners(unittest.TestCase):
    def test_repository_owners_are_canonical(self):
        self.assertEqual(co.findings(), [])

    def test_alias_unknown_and_placeholders(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'reg.yaml').write_text(REG, encoding='utf-8')
            (root / 'ok.md').write_text(doc('team:architecture'), encoding='utf-8')
            (root / 'alias.md').write_text(doc('team:web-architecture'), encoding='utf-8')
            (root / 'unknown.md').write_text(doc('team:otro'), encoding='utf-8')
            (root / 'placeholder.md').write_text(doc('"<team:responsable>"'), encoding='utf-8')
            (root / 'no-type.md').write_text('---\nowner: cualquiera\n---\n', encoding='utf-8')
            got = co.findings(root, root / 'reg.yaml')
            self.assertEqual(len(got), 2)
            self.assertIn("alias.md: owner 'team:web-architecture' es alias, usar 'team:architecture'", got)
            self.assertIn("unknown.md: owner 'team:otro' no registrado en owners-registry.yaml", got)

    def test_registry_maps_every_team_to_an_access_profile(self):
        import yaml
        teams = yaml.safe_load(co.REGISTRY.read_text(encoding='utf-8'))['teams']
        self.assertTrue(all(t.get('access_profile') and t.get('roles') for t in teams.values()))
        aliases = [a for t in teams.values() for a in t.get('aliases') or []]
        self.assertEqual(len(aliases), len(set(aliases)))
        self.assertFalse(set(aliases) & set(teams))


if __name__ == '__main__':
    unittest.main()
