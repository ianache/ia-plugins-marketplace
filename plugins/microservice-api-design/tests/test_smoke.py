import pytest
import json, subprocess, sys, tempfile, pathlib, yaml
ROOT=pathlib.Path(__file__).resolve().parents[1]
import re
version=json.loads((ROOT/'.claude-plugin/plugin.json').read_text(encoding='utf-8'))['version']
assert re.fullmatch(r'\d+\.\d+\.\d+',version),version
# la versión vigente (plugin.json) debe ser la última publicada en el CHANGELOG; así la prueba no se rompe en cada versión nueva
latest=re.search(r'(?m)^## \[(\d+\.\d+\.\d+)\]',(ROOT/'CHANGELOG.md').read_text(encoding='utf-8')).group(1)
assert version==latest,(version,latest)
assert len(list((ROOT/'skills').glob('*/SKILL.md')))==7


def _filled_handoff(scenario):
    # Una plantilla no es un artefacto: el test la rellena con valores válidos de ejemplo.
    import yaml as _yaml
    return _yaml.safe_dump({'handoff': {
        'service_id': 'tracking-svc', 'scenario': scenario,
        'knowledge_base': {'target': 'codebase/tracking-svc', 'design_ref': 'CL2-BC-001'},
        'source_repository': {'project': 'cl2/tracking-svc', 'target_branch': 'develop', 'source_ref': 'refs/heads/develop',
                              'source_commit': 'a' * 40},
        'architecture': {'adr_refs': ['ADR-014']},
        'artifacts': [{'id': 'API-TRACKING', 'source': 'to-be/api-integration-design.md', 'target': 'src/main/resources/api/api.yaml',
                       'action': 'update', 'validation': 'openapi-lint-and-compatibility'}],
        'controls': {'require_human_approval': True, 'publish_via_merge_request': True,
                     'require_adr_compliance': True, 'require_backward_compatibility': True}}})

WF = str(ROOT / 'scripts/workflow.py')


def _cli(ws, run_id, *args):
    return subprocess.run([sys.executable, WF, args[0], '--workspace', str(ws), '--run-id', run_id, *map(str, args[1:])], capture_output=True, text=True)


def _init(ws, run_id, scenario, scope='DSP-001', service='tracking-svc'):
    return _cli(ws, run_id, 'init', '--scope', scope, '--scenario', scenario, '--service', service)


@pytest.mark.parametrize("scenario", ["greenfield", "brownfield", "evolution"])
def test_workflow_scenario(scenario):
    with tempfile.TemporaryDirectory() as tmp:
      ws=pathlib.Path(tmp)/scenario; run=ws/'.iap_kbm'/'microservice-api-design'/'runs'/'test'
      (ws/'codebase'/'tracking-svc').mkdir(parents=True); (ws/'review-1.md').write_text('revisión', encoding='utf-8'); (ws/'MR.md').write_text('decisión', encoding='utf-8')
      assert _init(ws,'test',scenario).returncode==0
      assert _cli(ws,'test','check').returncode==0
      assert _cli(ws,'test','approve-gate','--gate','G0','--actor','human:test','--evidence','MR.md').returncode!=0
      manifest=yaml.safe_load((run/'scope.yaml').read_text());manifest['sources']=['DSP-001'];manifest['missing_sources']=[]
      (run/'scope.yaml').write_text(yaml.safe_dump(manifest))
      assert _cli(ws,'test','approve-gate','--gate','G0','--actor','human:test','--evidence','MR.md').returncode==0
      plan=yaml.safe_load((run/'plan.yaml').read_text())
      for gate in ['G1','G2','G3','G4']:
        for task in [t for t in plan['tasks'] if t['gate']==gate]:
          r=_cli(ws,'test','start','--task',task['id'],'--actor','agent:test'); assert r.returncode==0,r.stdout+r.stderr
          for out in task['outputs']:
            output=out['path']; f=ws/output;f.parent.mkdir(parents=True,exist_ok=True)
            f.write_text(_filled_handoff(scenario) if output.endswith('codebase-handoff.yaml') else (ROOT/'templates/fdt-manifest.yaml').read_text() if output.endswith('fdt-manifest.yaml') else 'test evidence')
            if output.endswith('fdt-manifest.yaml'):(f.parent/'CL2-FDT-001-registrar-distribuidor.md').write_text((ROOT/'templates/fdt-functionality.md').read_text())
          for step in ('review','complete'):
            r=_cli(ws,'test',step,'--task',task['id'],'--actor','human:test','--evidence','review-1.md'); assert r.returncode==0,r.stdout+r.stderr
        r=_cli(ws,'test','approve-gate','--gate',gate,'--actor','human:test','--evidence','MR.md')
        assert r.returncode==0,r.stdout+r.stderr
      assert _cli(ws,'test','status').returncode==0 and _cli(ws,'test','check').returncode==0


def test_init_fallido_es_atomico():
    # D-02: un init que falla por falta de codebase/<servicio> no deja carpeta; el reintento con el mismo run-id funciona
    with tempfile.TemporaryDirectory() as tmp:
        ws=pathlib.Path(tmp); run=ws/'.iap_kbm'/'microservice-api-design'/'runs'/'RUN-X'
        p=_init(ws,'RUN-X','greenfield','DSP-001','svc')
        assert p.returncode!=0 and 'codebase/svc' in (p.stdout+p.stderr)
        assert not run.exists() and not (ws/'design').exists()
        (ws/'codebase'/'svc').mkdir(parents=True)
        p=_init(ws,'RUN-X','greenfield','DSP-001','svc')
        assert p.returncode==0,p.stderr
        assert (run/'plan.yaml').exists()


def test_rutas_documentadas_coinciden_con_el_plan():
    # D-03: la tabla 3.2 de DOCUMENTACION debe coincidir con la ruta de cada tarea; ningún SKILL conserva el artefacto de plantilla
    doc=(ROOT/'DOCUMENTACION.md').read_text(encoding='utf-8')
    tabla=set(re.findall(r'^\| `([\w\-/]+\.(?:md|yaml))`',doc.split('### 3.2')[1].split('###')[0],re.M))
    for f in (ROOT/'skills').glob('*/SKILL.md'):
        assert '(ruta exacta' not in f.read_text(encoding='utf-8'),f
    with tempfile.TemporaryDirectory() as tmp:
        ws=pathlib.Path(tmp); (ws/'codebase'/'svc').mkdir(parents=True); run=ws/'.iap_kbm'/'microservice-api-design'/'runs'/'R'
        p=_init(ws,'R','evolution','D','svc')
        assert p.returncode==0,p.stderr
        plan=yaml.safe_load((run/'plan.yaml').read_text())
        base=(ws/'design'/'microservices'/'svc').resolve(); docs=(ws/'codebase'/'svc'/'docs').resolve()
        for t in plan['tasks']:
            o=t['outputs'][0]; out=(ws/o['path']).resolve()
            rel=out.relative_to(docs).as_posix() if o['type']=='C4' else out.relative_to(base).as_posix()
            assert rel in tabla,(rel,tabla)
        # D-10: EVT y C4 tienen tarea propia en los tres escenarios
        for sc in ('greenfield','brownfield','evolution'):
            assert _init(ws,sc,sc,'D','svc').returncode==0
            tipos={t['outputs'][0]['type'] for t in yaml.safe_load((ws/'.iap_kbm'/'microservice-api-design'/'runs'/sc/'plan.yaml').read_text())['tasks']}
            assert {'EVT','C4'}<=tipos,(sc,tipos)


def test_approve_gate_exige_prefijo_human():
    # D-07: --actor sin prefijo human: se rechaza
    with tempfile.TemporaryDirectory() as tmp:
        ws=pathlib.Path(tmp); (ws/'codebase'/'svc').mkdir(parents=True)
        assert _init(ws,'R','greenfield','D','svc').returncode==0
        p=_cli(ws,'R','approve-gate','--gate','G0','--actor','reviewer','--evidence','MR-1')
        assert p.returncode!=0 and 'human:' in (p.stdout+p.stderr)
