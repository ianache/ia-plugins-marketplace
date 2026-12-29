#!/usr/bin/env python3
"""Orquestador de Infrastructure Architecture Design (STD-RUN-001) sobre iap_kbm_core.

El grafo de tareas y gates sale de assets/dependency-map.yaml (fuente única). El core
escribe y controla el run; este fichero sólo declara el SPEC del plugin.
"""
import argparse, pathlib, sys

import yaml

_HERE = pathlib.Path(__file__).resolve()
ROOT = _HERE.parents[1]
_CORE_VERSION = '0.5.0'
_LOCAL_CORE = next((d / 'scripts' / 'iap_kbm_core' for d in _HERE.parents
                    if (d / 'scripts' / 'iap_kbm_core' / 'iap_kbm_core' / 'run_core.py').is_file()), None)
if _LOCAL_CORE is not None:
    sys.path.insert(0, str(_LOCAL_CORE))
from iap_kbm_core import run_core, __version__
if __version__ != _CORE_VERSION:
    raise RuntimeError('Core version mismatch: ' + __version__)

import json
_PM_FILE = next(d / 'assets' / 'pathmap.json' for d in _HERE.parents if (d / 'assets' / 'pathmap.json').is_file())
PM = json.loads(_PM_FILE.read_text(encoding='utf-8'))
PLUGIN_VERSION = json.loads((ROOT.parents[1] / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
PATHMAP_VERSION = PM['pathmap_version']
ORCH_ROOT = PM['orchestrator_root'].strip('/')
MAP = yaml.safe_load((ROOT / 'assets' / 'dependency-map.yaml').read_text(encoding='utf-8'))
MODES = tuple(MAP['modes'])


def init_args(p):
    p.add_argument('--mode', required=True, choices=MODES)


def build_plan(a):
    tasks = [{'id': t['id'], 'skill': t['skill'], 'gate': _gate_of(t['id']), 'depends_on': list(t['depends_on']),
              'requires_gates': list(t['requires_gates']), 'outputs': []}
             for t in MAP['modes'][a.mode]['tasks']]
    gates = [{'id': g['id'], 'title': g['title'], 'after': list(g['after']), 'proposal': 'optional', 'requires': []}
             for g in MAP['gates']]
    return {'tasks': tasks, 'gates': gates}


def _gate_of(task_id):
    """Gate de salida de una tarea: el gate cuyo `after` la contiene; las tareas sin gate propio no tienen."""
    for g in MAP['gates']:
        if task_id in g['after']:
            return g['id']
    return None


def init_meta(a):
    return {'mode': a.mode}


SPEC = {
    'plugin': 'infra-architecture-design',
    'plugin_version': PLUGIN_VERSION,
    'pathmap_version': PATHMAP_VERSION,
    'orchestrator_root': ORCH_ROOT,
    'build_plan': build_plan,
    'init_args': init_args,
    'init_meta': init_meta,
    'require_review': True,
    'gate_evidence': 'file',
}

if __name__ == '__main__':
    run_core.main(SPEC)
