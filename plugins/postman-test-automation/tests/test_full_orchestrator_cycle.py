#!/usr/bin/env python3
"""Full end-to-end DAG execution via orchestrator conductor: validates orchestrator dispatch pattern."""
import sys, pathlib, tempfile, json
from pathlib import Path

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent.parent / 'scripts'))


def test_full_orchestrator_cycle():
    """Test that orchestrator conducts full workflow with orchestrator dispatch pattern."""
    with tempfile.TemporaryDirectory() as ws:
        ws = Path(ws)
        run_id = "test-full-cycle"
        microservice = "test-service"
        environment = {
            "base_url": "https://api.qa.comsatel.com.pe",
            "client_credentials": "oauth2-token-test",
        }

        # Import conductor (implements orchestrator dispatch pattern)
        sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'skills' / 'postman-automation-orchestrator' / 'scripts'))
        from conductor import conduct_run

        # Conduct full orchestrated workflow
        result = conduct_run(
            workspace=str(ws),
            run_id=run_id,
            microservice=microservice,
            environment=environment,
            actor="test:automation"
        )

        assert result['success'], "Orchestrator workflow failed"
        produced_files = result['documents']
        print(f"[OK] Orchestrator completed workflow: {len(produced_files)} documents produced")

        # Verify all documents exist
        print("\n[Verification] Documents produced:")
        for task_id, path in produced_files.items():
            abs_path = Path(path) if Path(path).is_absolute() else ws / path
            assert abs_path.exists(), f"{task_id}: missing {abs_path}"
            size = abs_path.stat().st_size
            print(f"  OK: {task_id}: {path} ({size}B)")

        # Verify Postman.json structure
        postman_path = ws / f"codebase/{microservice}/tests/functional/Postman.json"
        assert postman_path.exists(), f"Postman.json not found at {postman_path}"
        with open(postman_path) as f:
            pdata = json.load(f)

        variables = {v['key']: v['value'] for v in pdata.get('variable', [])}
        assert 'base_url' in variables, "Missing base_url in Postman.json variables"
        assert 'client_credentials' in variables, "Missing client_credentials in Postman.json variables"
        endpoints = len(pdata.get('item', []))
        assert endpoints > 0, "Postman.json has no endpoints"
        print(f"[OK] Postman.json: {endpoints} endpoints, {len(variables)} environment variables")

        # Verify run state
        from workflow import SPEC
        _core = next(d / 'scripts' / 'iap_kbm_core' for d in pathlib.Path(__file__).resolve().parents
                     if (d / 'scripts' / 'iap_kbm_core' / 'iap_kbm_core' / 'run_core.py').is_file())
        sys.path.insert(0, str(_core))
        from iap_kbm_core import run_core
        r = run_core.Run(str(ws), run_id, SPEC).open()
        probs = r.problems()
        assert not probs, f"Run has problems: {probs}"
        print(f"[OK] Run state: no structural problems")

        # Verify gates
        for gate_id in ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']:
            gate_state = r.gstat(gate_id)
            assert gate_state == 'APPROVED', f"{gate_id} not approved (state: {gate_state})"
        print("[OK] All gates approved")

        print("\nSUCCESS: FULL ORCHESTRATOR CYCLE VERIFIED - ORCHESTRATOR DISPATCH PATTERN VALIDATED")
        return True


if __name__ == '__main__':
    try:
        test_full_orchestrator_cycle()
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ FAILED: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
