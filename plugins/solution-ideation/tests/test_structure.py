import unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class TestPlugin(unittest.TestCase):
 def test_manifest(self):
  d=json.loads((ROOT/'.claude-plugin/plugin.json').read_text());self.assertEqual(d['name'],'solution-ideation')
 def test_skills_and_resources(self):
  dirs=list((ROOT/'skills').iterdir());self.assertEqual(len(dirs),7)
  for d in dirs:
   self.assertTrue((d/'SKILL.md').exists())
   for f in ('references/contract.md','references/gate-checklist.md','references/technical-guidance.md','templates/deliverable.md','templates/gate-evidence.yaml','scripts/validate.py','examples/README.md','assets/README.md'):self.assertTrue((d/f).is_file(),f'{d.name}/{f}')
 def test_json_solo_manifiestos_y_pathmap(self):
  for p in ROOT.rglob('*.json'):
   if 'node_modules' in p.parts: continue
   json.loads(p.read_text(encoding='utf-8'))
  self.assertFalse([p for p in ROOT.rglob('*.json') if p.name not in ('plugin.json','pathmap.json')], 'JSON operativo: debe ser YAML (STD-RUN-001)')
 def test_yaml_operativo(self):
  import yaml
  for p in list(ROOT.rglob('*.yaml')):
   self.assertIsInstance(yaml.safe_load(p.read_text(encoding='utf-8')), (dict, list), p.name)
 def test_frontmatter(self):
  for p in (ROOT/'skills').glob('*/SKILL.md'):
   s=p.read_text();self.assertTrue(s.startswith('---\n'));self.assertIn('\nname:',s);self.assertIn('\ndescription:',s)
if __name__=='__main__':unittest.main()
