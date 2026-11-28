#!/usr/bin/env python3
"""Control local del run de ssp-closure con el núcleo común STD-RUN-001 (run_core.py). No autentica actores, consulta GitLab ni aprueba decisiones de negocio/calidad. Requiere PyYAML."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run_core

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
PATHMAP = json.loads((PLUGIN / 'assets' / 'pathmap.json').read_text(encoding='utf-8-sig'))
PLUGIN_VERSION = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
TASKS = [
    {'id': 'T1', 'skill': 'review-agenda', 'gate': 'REVIEW_AGENDA_GATE', 'requires': []},
    {'id': 'T2', 'skill': 'review-status-report', 'gate': 'REVIEW_REPORT_GATE', 'requires': ['REVIEW_AGENDA_GATE']},
    {'id': 'T3', 'skill': 'retro-agenda', 'gate': 'RETRO_AGENDA_GATE', 'requires': ['REVIEW_AGENDA_GATE', 'REVIEW_REPORT_GATE']},
    {'id': 'T4', 'skill': 'retro-experiment-tracker', 'gate': 'RETRO_TRACKER_GATE', 'requires': ['RETRO_AGENDA_GATE']},
    {'id': 'T5', 'skill': 'release-readiness', 'gate': 'RELEASE_READINESS_GATE', 'requires': ['REVIEW_REPORT_GATE']},
]
GATES = [t['gate'] for t in TASKS]
# Tipos OKF que produce la skill de cada gate (SKILL.md de ssp-closure). retro-experiment-tracker no produce documentos OKF.
GATE_TYPES = {'REVIEW_AGENDA_GATE': ['CLS'], 'REVIEW_REPORT_GATE': ['STR'], 'RETRO_AGENDA_GATE': ['CLS'], 'RELEASE_READINESS_GATE': ['STR']}


def _outputs(gate): return [{'type': t, 'path': PATHMAP['document_types'][t].rstrip('/')} for t in GATE_TYPES.get(gate, [])]


def init_args(p):
    p.add_argument('--project-id', required=True); p.add_argument('--ssp-id', required=True); p.add_argument('--period', required=True)


def build_plan(a):
    tasks = [{'id': t['id'], 'skill': t['skill'], 'gate': t['gate'], 'depends_on': [], 'requires_gates': t['requires'], 'outputs': _outputs(t['gate'])} for t in TASKS]
    gates = [{'id': t['gate'], 'title': t['gate'], 'after': [t['id']], 'requires': t['requires'], 'proposal': 'required'} for t in TASKS]
    return {'tasks': tasks, 'gates': gates}


def init_meta(a):
    return {'project_id': a.project_id, 'ssp_id': a.ssp_id, 'period': a.period, 'workflow_scope': ['sprint-review', 'sprint-retrospective', 'release-readiness'], 'product_lifecycle_mode': 'not-applicable'}


def _legacy_adapt(plan, g):
    for t in plan['tasks']: t['outputs'] = _outputs(t['gate'])


def check_extra(r):
    return [] if r.run.get('pathmap_version') == PATHMAP['pathmap_version'] else ['versión de pathmap distinta de ' + PATHMAP['pathmap_version']]


SPEC = {'plugin': 'ssp-closure', 'plugin_version': PLUGIN_VERSION, 'pathmap_version': PATHMAP['pathmap_version'], 'orchestrator_root': PATHMAP['operational_artifacts']['orchestrator_root'],
        'build_plan': build_plan, 'init_args': init_args, 'init_meta': init_meta, 'check_extra': check_extra, 'require_review': True, 'legacy': 'family-d', 'legacy_adapt': _legacy_adapt}

if __name__ == '__main__':
    run_core.main(SPEC)
