import unittest, tempfile, importlib.util, hashlib, json, re, subprocess, sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
WF_PATH=ROOT/"skills/infrastructure-orchestrator/scripts/workflow.py"
def load_module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
wf=load_module(WF_PATH,"wf")
BS=chr(92)+"n"
def frontmatter(path):
 m=re.match(r"\A---\n(.*?)\n---\n",Path(path).read_text(encoding="utf8"),re.S);return yaml.safe_load(m.group(1)) if m else None
def render(template,dest):
 dest.write_text(re.sub(r"\{\{ [a-z_]+ \}\}","x",template.read_text(encoding="utf8")),encoding="utf8");return dest
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class TestPlugin(unittest.TestCase):
 def test_structure(self):
  names=list((ROOT/"skills").iterdir());self.assertEqual(len(names),7)
  for p in names:
   for d in ("assets","templates","scripts","resources","examples"):self.assertTrue((p/d).is_dir())
   self.assertTrue((p/"SKILL.md").is_file())
 def test_templates(self):
  for p in (ROOT/"skills").iterdir():
   for t in p.glob("templates/*-okf.md"):
    s=t.read_text();self.assertIn("sources:",s);self.assertIn("generated:",s)
 def test_validate_accepts_rendered_templates(self):
  with tempfile.TemporaryDirectory() as d:
   for p in (ROOT/"skills").iterdir():
    v=load_module(p/"scripts/validate.py","v_"+p.name)
    for t in p.glob("templates/*-okf.md"):self.assertTrue(v.validate(render(t,Path(d)/t.name)))
 def test_validate_rejects_bad_artifacts(self):
  v=load_module(ROOT/"skills/infrastructure-orchestrator/scripts/validate.py","v")
  with tempfile.TemporaryDirectory() as d:
   t=ROOT/"skills/infrastructure-architecture-design/templates/topology-okf.md"
   ok=render(t,Path(d)/"ok.md")
   with self.assertRaises(ValueError):v.validate(t)
   (Path(d)/"nofm.md").write_text("# no frontmatter\n");self.assertRaises(ValueError,v.validate,Path(d)/"nofm.md")
   (Path(d)/"nostatus.md").write_text(ok.read_text(encoding="utf8").replace("status: draft\n",""),encoding="utf8");self.assertRaises(ValueError,v.validate,Path(d)/"nostatus.md")
   (Path(d)/"crlf.md").write_bytes(ok.read_text(encoding="utf8").replace("\n","\r\n").encode());self.assertTrue(v.validate(Path(d)/"crlf.md"))
 def test_pathmap_is_single_source_under_comsatel(self):
  pm=json.loads((ROOT/"assets/pathmap.json").read_text())
  self.assertEqual(pm["orchestrator_root"],".iap_kbm/infra-architecture-design/runs/")
  self.assertEqual(sorted(pm["document_types"]),sorted(pm["artifacts"]))
  for v in pm["document_types"].values():self.assertTrue(v.startswith(pm["output_root"]+"/"),v)
  self.assertEqual(list(ROOT.glob("skills/*/assets/pathmap.json")),[])
 def test_pathmap_okf_types_match_templates_and_catalogs(self):
  # D-15: okf_types documenta la equivalencia slug -> código OKF; debe coincidir con catálogos y plantillas
  pm=json.loads((ROOT/"assets/pathmap.json").read_text(encoding="utf8"));ok=pm["okf_types"]
  cat={}
  for p in (ROOT/"skills").iterdir():
   cat.update(yaml.safe_load((p/"assets/artifact-catalog.yaml").read_text(encoding="utf8"))["types"])
  self.assertEqual(ok,{k:cat[k] for k in ok});self.assertEqual(sorted(ok),sorted(cat))
  for k in pm["document_types"]:self.assertIn(k,ok)
 def test_documentacion_sin_rutas_con_barras_invertidas(self):
  txt=(ROOT/"skills/infrastructure-orchestrator/SKILL.md").read_text(encoding="utf8")
  self.assertNotIn(chr(92)+"comsatel",txt);self.assertIn(".iap_kbm/infra-architecture-design/runs/<run-id>/",txt)
  self.assertIn("v"+json.loads((ROOT/".claude-plugin/plugin.json").read_text())["version"],(ROOT/"README.md").read_text(encoding="utf8").splitlines()[0])
 def test_plugin_files_parse(self):
  for rel in ("commands/infrastructure-plan.md","agents/infrastructure-architect.md"):
   fm=frontmatter(ROOT/rel);self.assertIsInstance(fm,dict,rel);self.assertTrue(fm.get("description"),rel)
  self.assertEqual(frontmatter(ROOT/"agents/infrastructure-architect.md")["name"],"infrastructure-architect")
  for p in (ROOT/"skills").iterdir():
   fm=frontmatter(p/"SKILL.md");self.assertEqual(fm["name"],p.name);self.assertTrue(fm["description"])
 def test_no_literal_backslash_n_in_text_files(self):
  for f in ROOT.rglob("*"):
   if f.is_file() and f.suffix in (".md",".yaml",".json") and "standards" not in f.parts:
    self.assertNotIn(BS,f.read_text(encoding="utf8"),str(f.relative_to(ROOT)))
 def test_descriptions_route_to_orchestrator(self):
  orch=frontmatter(ROOT/"skills/infrastructure-orchestrator/SKILL.md")["description"]
  self.assertNotIn("assigns a contract-bound task",orch);self.assertIn("Use when the user asks",orch)
  for p in (ROOT/"skills").iterdir():
   if p.name!="infrastructure-orchestrator":self.assertIn("dispatched by infrastructure-orchestrator",frontmatter(p/"SKILL.md")["description"])
 def test_result_contract_matches_state_machine(self):
  sm=yaml.safe_load((ROOT/"skills/infrastructure-orchestrator/resources/state-machine.yaml").read_text())
  for p in (ROOT/"skills").iterdir():
   oc=yaml.safe_load((p/"resources/output-contract.yaml").read_text())
   self.assertEqual(oc["result_status_values"],sm["specialist_result_statuses"]);self.assertNotIn("COMPLETED",oc["result_status_values"])
   self.assertTrue(set(sm["specialist_result_statuses"])<=set(sm["states"]))
 def test_types_and_sections(self):
  v=load_module(ROOT/"skills/infrastructure-orchestrator/scripts/validate.py","vt")
  with tempfile.TemporaryDirectory() as d:
   cat={}
   for p in (ROOT/"skills").iterdir():
    c=yaml.safe_load((p/"assets/artifact-catalog.yaml").read_text(encoding="utf8"))
    self.assertEqual(sorted(c["artifacts"]),sorted(c["types"]))
    for a,sg in c["types"].items():
     t=p/f"templates/{a}-okf.md";self.assertEqual(frontmatter(t)["type"],sg);cat[a]=sg
   self.assertEqual(len(cat),22);self.assertNotIn("DOC",cat.values())
   t=ROOT/"skills/infrastructure-architecture-design/templates/topology-okf.md"
   ok=render(t,Path(d)/"ok.md")
   (Path(d)/"doc.md").write_text(ok.read_text(encoding="utf8").replace("type: ITP","type: DOC"),encoding="utf8");self.assertRaises(ValueError,v.validate,Path(d)/"doc.md")
   (Path(d)/"sec.md").write_text(ok.read_text(encoding="utf8").replace("## Alcance","## Otro"),encoding="utf8");self.assertRaises(ValueError,v.validate,Path(d)/"sec.md")
if __name__=="__main__":unittest.main()
