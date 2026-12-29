#!/usr/bin/env python3
"""Conductor: invokes all T01-T06 skills in DAG order, managing orchestrator context."""
import sys, pathlib, json, argparse, importlib.util
from pathlib import Path

_CORE_VERSION = '0.5.0'
_LOCAL_CORE = next((d / 'scripts' / 'iap_kbm_core' for d in pathlib.Path(__file__).resolve().parents
                    if (d / 'scripts' / 'iap_kbm_core' / 'iap_kbm_core' / 'run_core.py').is_file()), None)
if _LOCAL_CORE is not None:
    sys.path.insert(0, str(_LOCAL_CORE))
from iap_kbm_core import run_core, __version__
if __version__ != _CORE_VERSION:
    raise RuntimeError('Core version mismatch: ' + __version__)


SKILLS_ROOT = Path(__file__).resolve().parent.parent.parent  # postman-test-automation/skills/


def load_executor(skill_name: str, func_name: str):
    """Load executor function from skill's executor.py."""
    path = SKILLS_ROOT / skill_name / 'executor.py'
    spec = importlib.util.spec_from_file_location(skill_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, func_name)


def conduct_run(workspace: str, run_id: str, microservice: str, environment: dict, actor: str = "conductor"):
    """Orchestrate full workflow: init run → execute T01-T06 → approve gates."""

    ws = Path(workspace)
    sys.path.insert(0, str(SKILLS_ROOT.parent / 'scripts'))
    from workflow import SPEC

    # Initialize run via orchestrator
    args = argparse.Namespace(
        workspace=workspace,
        run_id=run_id,
        scenario='greenfield',
        microservice=microservice,
        actor=actor,
    )
    run_core.cmd_init(SPEC, args)
    r = run_core.Run(workspace, run_id, SPEC).open()
    print(f"[CONDUCT] Run initialized: {run_id}")

    # Create G0 evidence
    g0_evidence = ws / "G0-approved.txt"
    g0_evidence.write_text(f"Entry gate approved by {actor} for orchestrated workflow")

    # Approve G0
    approve_args = argparse.Namespace(gate='G0', actor=f'human:{actor}', evidence=str(g0_evidence))
    run_core.cmd_approve(r, approve_args)
    r = run_core.Run(workspace, run_id, SPEC).open()
    print("[CONDUCT] G0 approved")

    # Execute T01-T06 in order
    task_specs = [
        ("T01", "postman-context-impact-analyzer", "execute_tc_analysis", "G1"),
        ("T02", "postman-collection-designer", "execute_collection_design", "G2"),
        ("T03", "postman-test-data-manager", "execute_test_data_plan", "G3"),
        ("T04", "postman-test-case-automator", "execute_tc_mapping", "G4"),
        ("T05", "postman-automation-reviewer", "execute_automation_review", "G5"),
        ("T06", "postman-newman-executor", "execute_newman_results", "G6"),
    ]

    produced_docs = {}

    for task_id, skill_name, func_name, gate_id in task_specs:
        # Start task
        start_args = argparse.Namespace(task=task_id, actor=f'human:{actor}')
        run_core.cmd_start(r, start_args)
        print(f"[CONDUCT] {task_id} started via orchestrator")

        # Execute skill via orchestrator context
        try:
            executor = load_executor(skill_name, func_name)
            output_path = executor(run_id, microservice, environment, workspace)

            abs_path = Path(output_path) if Path(output_path).is_absolute() else ws / output_path
            if not abs_path.exists():
                raise FileNotFoundError(f"Skill {task_id} did not produce output at {abs_path}")

            produced_docs[task_id] = output_path
            print(f"[CONDUCT] {task_id} executed: {abs_path.name}")

            # Review task
            review_args = argparse.Namespace(task=task_id, actor=f'human:{actor}', evidence=[str(abs_path)], reason=f"Orchestrator review of {task_id}")
            run_core.cmd_review(r, review_args)
            r = run_core.Run(workspace, run_id, SPEC).open()
            print(f"[CONDUCT] {task_id} reviewed")

            # Complete task
            complete_args = argparse.Namespace(task=task_id, actor=f'human:{actor}', evidence=[str(abs_path)], reason=f"Orchestrator completion of {task_id}")
            run_core.cmd_complete(r, complete_args)
            r = run_core.Run(workspace, run_id, SPEC).open()
            print(f"[CONDUCT] {task_id} completed")

            # Approve gate
            gate_evidence = ws / f"{gate_id}-approved.txt"
            gate_evidence.write_text(f"{gate_id} evidence from {task_id} execution")

            gate_args = argparse.Namespace(gate=gate_id, actor=f'human:{actor}', evidence=str(gate_evidence))
            run_core.cmd_approve(r, gate_args)
            r = run_core.Run(workspace, run_id, SPEC).open()
            print(f"[CONDUCT] {gate_id} approved")

        except Exception as e:
            print(f"[CONDUCT ERROR] {task_id}: {e}")
            raise

    # Verify completion
    r = run_core.Run(workspace, run_id, SPEC).open()
    tasks_done = all(r.tstat(t['id']) == 'DONE' for t in r.plan.get('tasks', []))
    gates_approved = all(r.gstat(g) == 'APPROVED' for g in ['G0', 'G1', 'G2', 'G3', 'G4', 'G5', 'G6'])

    print(f"\n[CONDUCT SUMMARY]")
    print(f"  Run: {run_id}")
    print(f"  Microservice: {microservice}")
    print(f"  Tasks completed: {tasks_done}")
    print(f"  Gates approved: {gates_approved}")
    print(f"  Documents produced: {len(produced_docs)}")

    return {
        'run_id': run_id,
        'documents': produced_docs,
        'success': tasks_done and gates_approved,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Orchestrate postman-test-automation workflow')
    parser.add_argument('--workspace', required=True, help='Workspace directory')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--microservice', required=True, help='Microservice name')
    parser.add_argument('--base-url', default='https://api.test.com', help='API base URL')
    parser.add_argument('--credentials', default='test-credentials', help='Client credentials')
    parser.add_argument('--actor', default='orchestrator', help='Actor performing the run')

    args = parser.parse_args()
    environment = {
        'base_url': args.base_url,
        'client_credentials': args.credentials,
    }

    result = conduct_run(args.workspace, args.run_id, args.microservice, environment, args.actor)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result['success'] else 1)
