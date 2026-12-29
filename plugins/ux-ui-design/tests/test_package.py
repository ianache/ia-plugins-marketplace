import unittest,subprocess,sys,tempfile,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PluginTest(unittest.TestCase):
 def test_structure(self):subprocess.run([sys.executable,str(ROOT/'scripts/validate_plugin.py')],check=True)
 def test_scenarios(self):
  common={'run.yaml','plan.yaml','ledger.yaml','gates.yaml','events.jsonl','tasks','gates'}
  for scenario in ['Greenfield','Brownfield','Evolution']:
   with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable,str(ROOT/'scripts/workflow.py'),'init','--workspace',tmp,'--run-id','lab-001','--scenario',scenario],check=True)
    run=Path(tmp)/'.iap_kbm/ux-ui-design/runs/lab-001'
    self.assertTrue(common<=set(__import__('os').listdir(run)))
if __name__=='__main__':unittest.main()
