import pytest


def test_gate_requires_human_decision_ref():
    """Gate approval must have decision_ref: human:<actor>."""
    gate = {
        'id': 'G0',
        'task': 'orchestrator',
        'proposal': {
            'result': 'READY',
            'timestamp': '2026-12-11T10:00:00Z',
            'proposed_by': 'orchestrator',
            'evidence_ref': ['execution-plan.yaml', 'task-ledger.yaml', 'gate-register.yaml']
        },
        'decision': {
            'result': 'APPROVED',
            'decision_ref': 'human:qa-lead',
            'timestamp': '2026-12-11T10:05:00Z',
            'notes': 'Approved by QA lead'
        }
    }

    # Validation logic
    if gate['decision']['result'] == 'APPROVED':
        assert 'human:' in gate['decision']['decision_ref'], \
            f"Gate {gate['id']} approved but decision_ref does not start with 'human:'"


def test_gate_no_self_approval():
    """Orquestador (not a task) cannot self-approve G0."""
    g0_bad = {
        'id': 'G0',
        'task': 'orchestrator',
        'decision': {
            'result': 'APPROVED',
            'decision_ref': 'orchestrator',  # WRONG: not a human!
            'timestamp': '2026-12-11T10:00:00Z'
        }
    }

    # Validation logic: reject if decision_ref is orchestrator itself
    if g0_bad['decision']['result'] == 'APPROVED':
        assert g0_bad['decision']['decision_ref'] != g0_bad['task'], \
            f"Gate {g0_bad['id']} (task {g0_bad['task']}) cannot self-approve"


def test_gate_proposal_before_decision():
    """Gate must have proposal.result before decision.result."""
    gate = {
        'id': 'G1',
        'proposal': {
            'result': 'READY',
            'timestamp': '2026-12-11T10:10:00Z',
            'proposed_by': 'T01'
        },
        'decision': {
            'result': None,  # Awaiting human
            'decision_ref': None,
            'timestamp': None
        }
    }

    assert gate['proposal']['result'] is not None, "Proposal result must be set before decision"
    assert gate['proposal']['result'] in ['READY', 'CONDITIONAL', 'NOT_READY'], \
        f"Invalid proposal result: {gate['proposal']['result']}"


def test_gate_register_all_gates_initialized():
    """Gate register must have G0 through G6."""
    gate_register = {
        'run_id': 'RUN-20261211-001',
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

    gate_ids = {g['id'] for g in gate_register['gates']}
    expected_gates = {'G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6'}
    assert gate_ids == expected_gates, f"Missing gates: {expected_gates - gate_ids}"


def test_gate_decision_blocks_downstream():
    """Without human decision on G1, T02 and T03 should be blocked."""
    gate_register = [
        {'id': 'G1', 'task': 'T01', 'decision': {'result': None, 'decision_ref': None}},
    ]

    # Task T02 depends on G1
    # Logic: Can start T02 only if G1.decision.result == 'APPROVED'
    g1 = gate_register[0]
    can_start_t02 = g1['decision']['result'] == 'APPROVED'

    assert not can_start_t02, "T02 should be blocked when G1 decision is None"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
