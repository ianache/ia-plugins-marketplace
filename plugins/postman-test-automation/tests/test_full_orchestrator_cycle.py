#!/usr/bin/env python3
"""Full end-to-end DAG execution: init → execute 6 skills → approve gates → verify complete."""
import sys, pathlib, json, tempfile, importlib.util
from pathlib import Path

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent.parent / 'scripts'))
import run_core
import argparse

SKILLS_ROOT = pathlib.Path(__file__).parent.parent / 'skills'


def load_executor(skill_name: str, func_name: str):
    path = SKILLS_ROOT / skill_name / 'executor.py'
    spec = importlib.util.spec_from_file_location(skill_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, func_name)


def test_full_orchestrator_cycle():
    with tempfile.TemporaryDirectory() as ws:
        ws = Path(ws)
        run_id = "test-full-cycle"
        microservice = "test-service"
        environment = {
            "base_url": "https://api.qa.comsatel.com.pe",
            "client_credentials": "oauth2-token-test",
        }

        sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'scripts'))
        from workflow import SPEC

        # --- Initialize run ---
        args = argparse.Namespace(
            workspace=str(ws),
            run_id=run_id,
            scenario='greenfield',
            microservice=microservice,
            actor='test:automation',
        )
        run_core.cmd_init(SPEC, args)
        r = run_core.Run(str(ws), run_id, SPEC).open()
        print(f"[OK] Run initialized")

        # --- Create G0 evidence file ---
        g0_evidence = ws / "G0-entry-approved.txt"
        g0_evidence.write_text("Entry gate approved for orchestrator cycle verification")

        # --- Approve G0 ---
        approve_args = argparse.Namespace(gate='G0', actor='human:test', evidence=str(g0_evidence))
        run_core.cmd_approve(r, approve_args)
        r = run_core.Run(str(ws), run_id, SPEC).open()
        print("[OK] G0 approved")

        # --- Execute each task T01-T06 ---
        tasks_and_gates = [
            ("T01", "postman-context-impact-analyzer", "execute_tc_analysis", "G1"),
            ("T02", "postman-collection-designer", "execute_collection_design", "G2"),
            ("T03", "postman-test-data-manager", "execute_test_data_plan", "G3"),
            ("T04", "postman-test-case-automator", "execute_tc_mapping", "G4"),
            ("T05", "postman-automation-reviewer", "execute_automation_review", "G5"),
            ("T06", "postman-newman-executor", "execute_newman_results", "G6"),
        ]

        produced_files = []
        for task_id, skill, func, gate_id in tasks_and_gates:
            # Start task
            start_args = argparse.Namespace(task=task_id, actor="human:test")
            run_core.cmd_start(r, start_args)
            print(f"[OK] {task_id} started")

            # Execute
            executor = load_executor(skill, func)
            output_path = executor(run_id, microservice, environment, str(ws))
            produced_files.append((task_id, output_path))

            abs_path = Path(output_path) if Path(output_path).is_absolute() else ws / output_path
            assert abs_path.exists(), f"{task_id}: file not created: {abs_path}"
            print(f"[OK] {task_id} executed: {abs_path.name}")

            # Review
            review_args = argparse.Namespace(
                task=task_id,
                actor="human:test",
                evidence=[str(abs_path)],
                reason=f"Verification of {task_id}",
            )
            run_core.cmd_review(r, review_args)
            print(f"[OK] {task_id} reviewed")

            # Complete
            complete_args = argparse.Namespace(
                task=task_id,
                actor="human:test",
                evidence=[str(abs_path)],
                reason=f"Completion of {task_id}",
            )
            run_core.cmd_complete(r, complete_args)
            print(f"[OK] {task_id} completed")

            # Reload and approve gate
            r = run_core.Run(str(ws), run_id, SPEC).open()
            assert r.tstat(task_id) == 'DONE'

            approve_args = argparse.Namespace(gate=gate_id, actor='human:test', evidence=str(abs_path))
            run_core.cmd_approve(r, approve_args)
            r = run_core.Run(str(ws), run_id, SPEC).open()
            print(f"[OK] {gate_id} approved")

        # --- Verify all documents ---
        print("\n[Verification] Documents produced:")
        for task_id, path in produced_files:
            abs_path = Path(path) if Path(path).is_absolute() else ws / path
            assert abs_path.exists(), f"{task_id}: missing {abs_path}"
            size = abs_path.stat().st_size
            print(f"  OK: {task_id}: {abs_path.relative_to(ws)} ({size}B)")

        # --- Verify Postman.json ---
        postman_path = ws / f"codebase/{microservice}/tests/functional/Postman.json"
        assert postman_path.exists(), f"Postman.json not found"
        with open(postman_path) as f:
            pdata = json.load(f)

        # Check environment variables
        variables = {v['key']: v['value'] for v in pdata.get('variable', [])}
        assert variables.get('base_url') == environment['base_url'], "base_url mismatch"
        assert variables.get('client_credentials') == environment['client_credentials'], "client_credentials mismatch"
        print(f"[OK] Postman.json: {len(pdata.get('item', []))} endpoints, {len(variables)} env vars")

        # --- Check run state ---
        probs = r.problems()
        assert not probs, f"Run has problems: {probs}"
        print(f"[OK] Run state: no structural problems")

        # --- Verify all gates approved ---
        for gate_id in ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6']:
            assert r.gstat(gate_id) == 'APPROVED', f"{gate_id} not approved"
        print("[OK] All gates approved")

        print("\nSUCCESS: FULL ORCHESTRATOR CYCLE VERIFIED")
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
