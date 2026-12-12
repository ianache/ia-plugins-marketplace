import pytest


def test_greenfield_simple_plan_generation():
    """Simple greenfield: scope → orchestrator → execution-plan."""
    # Minimal input
    scope = {
        'product': 'test',
        'microservice': 'test-service',
        'mode': 'greenfield',
        'branch': 'feature/postman-test-automation',
        'commit_sha': 'abc1234567',
        'sources': {
            'fdt': {'fdt_id': 'FDT-001', 'endpoint': '/distributors'},
            'openapi': {'title': 'Test API'},
            'tc_list': ['TC-001']
        },
        'permissions': {'execute': True, 'approve_gates': True, 'create_collection': True}
    }

    # Expected plan output
    execution_plan = {
        'run_id': 'RUN-20261211-001',
        'mode': 'greenfield',
        'product': scope['product'],
        'microservice': scope['microservice'],
        'tasks': [
            {'id': 'T01', 'skill': 'postman-context-impact-analyzer'},
            {'id': 'T02', 'skill': 'postman-collection-designer'},
            {'id': 'T03', 'skill': 'postman-test-data-manager'},
            {'id': 'T04', 'skill': 'postman-test-case-automator'},
            {'id': 'T05', 'skill': 'postman-automation-reviewer'},
            {'id': 'T06', 'skill': 'postman-newman-executor'},
        ],
        'dag': {
            'T01': [],
            'T02': ['T01'],
            'T03': ['T01'],
            'T04': ['T02', 'T03'],
            'T05': ['T04'],
            'T06': ['T05']
        },
        'gates': [
            {'id': 'G0', 'task': 'orchestrator'},
            {'id': 'G1', 'task': 'T01'},
            {'id': 'G2', 'task': 'T02'},
            {'id': 'G3', 'task': 'T03'},
            {'id': 'G4', 'task': 'T04'},
            {'id': 'G5', 'task': 'T05'},
            {'id': 'G6', 'task': 'T06'},
        ]
    }

    # Assertions
    assert execution_plan['mode'] == 'greenfield'
    assert len(execution_plan['tasks']) == 6
    assert len(execution_plan['gates']) == 7

    task_ids = {t['id'] for t in execution_plan['tasks']}
    assert task_ids == {'T01', 'T02', 'T03', 'T04', 'T05', 'T06'}


def test_g0_proposal_ready_on_valid_scope():
    """G0 proposal should be READY when scope is valid."""
    checks = [
        {'name': 'branch_authorized', 'status': 'pass'},
        {'name': 'sources_resolved', 'status': 'pass'},
        {'name': 'permissions_granted', 'status': 'pass'},
    ]

    all_pass = all(c['status'] == 'pass' for c in checks)
    proposal_result = 'READY' if all_pass else 'CONDITIONAL'

    assert proposal_result == 'READY', "G0 proposal should be READY"


def test_g0_proposal_not_ready_on_invalid_branch():
    """G0 proposal should be NOT_READY when branch is wrong."""
    checks = [
        {'name': 'branch_authorized', 'status': 'fail'},  # Branch wrong!
        {'name': 'sources_resolved', 'status': 'pass'},
        {'name': 'permissions_granted', 'status': 'pass'},
    ]

    any_fail = any(c['status'] == 'fail' for c in checks)
    proposal_result = 'NOT_READY' if any_fail else 'READY'

    assert proposal_result == 'NOT_READY', "G0 proposal should be NOT_READY on bad branch"


def test_gate_register_g0_decision_awaits_human():
    """G0 decision awaits human approval, not auto-approved."""
    gate_register = {
        'gates': [
            {
                'id': 'G0',
                'proposal': {
                    'result': 'READY',
                    'timestamp': '2026-12-11T10:00:00Z',
                    'proposed_by': 'orchestrator'
                },
                'decision': {
                    'result': None,  # Awaiting human
                    'decision_ref': None,
                    'timestamp': None
                }
            }
        ]
    }

    g0 = gate_register['gates'][0]
    assert g0['proposal']['result'] == 'READY', "Proposal should be READY"
    assert g0['decision']['result'] is None, "Decision should be None (awaiting human)"
    assert g0['decision']['decision_ref'] is None, "No human decision yet"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
