#!/usr/bin/env python3
"""Behavioral execution tests for cmd_complete, cmd_approve, cmd_check --ci
Executes the commands themselves (not just underlying functions)
"""

import unittest
import tempfile
import yaml
from pathlib import Path
import sys
import os
from io import StringIO

sys.path.insert(0, os.path.dirname(__file__))

from iap_kbm_core.run_core import Run, cmd_complete, cmd_approve, cmd_check
from iap_kbm_core.okf_promote import okf_promote


class TestCmdCompleteBehavioral(unittest.TestCase):
    """CA-03.1: cmd_complete validates and completes tasks"""

    def test_cmd_complete_executes_on_valid_task(self):
        """cmd_complete executes successfully on valid task with outputs"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            # Setup Run structure
            orchestrator_root = '.test_runs'
            run_id = 'run-001'
            (tmp_path / orchestrator_root).mkdir()
            run_dir = tmp_path / orchestrator_root / run_id
            run_dir.mkdir(parents=True)

            # Create valid output
            outputs_dir = tmp_path / 'outputs'
            outputs_dir.mkdir()
            source = tmp_path / 'source.md'
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            valid_output = outputs_dir / 'us.md'
            valid_output.write_text("---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# OK")

            # Setup spec and YAML files
            spec = {
                'orchestrator_root': orchestrator_root,
                'tasks': {'T-001': {'outputs': [{'path': 'outputs/us.md', 'type': 'US'}]}},
                'require_review': False
            }

            plan = {
                'tasks': [{'id': 'T-001', 'gate': 'G-001', 'outputs': [{'path': 'outputs/us.md', 'type': 'US'}]}],
                'gates': []
            }

            ledger = {'tasks': {'T-001': {'status': 'IN_PROGRESS', 'evidence': []}}, 'history': []}

            with open(run_dir / 'run.yaml', 'w') as f: yaml.dump({'status': 'IN_PROGRESS'}, f)
            with open(run_dir / 'plan.yaml', 'w') as f: yaml.dump(plan, f)
            with open(run_dir / 'ledger.yaml', 'w') as f: yaml.dump(ledger, f)
            with open(run_dir / 'gates.yaml', 'w') as f: yaml.dump({}, f)

            # Setup evidence
            (tmp_path / 'evidence.txt').write_text('content')
            (run_dir / 'tasks' / 'T-001' / 'evidence').mkdir(parents=True)

            r = Run(str(tmp_path), run_id, spec).open()

            class Args:
                task = 'T-001'
                evidence = ['evidence.txt']
                actor = 'test:user'
                reason = 'testing'

            old_stdout = sys.stdout
            sys.stdout = StringIO()
            try:
                cmd_complete(r, Args())
                self.assertEqual(r.tstat('T-001'), 'DONE')
            finally:
                sys.stdout = old_stdout


class TestCmdApproveBehavioral(unittest.TestCase):
    """CA-03.2: cmd_approve validates artifacts before promotion"""

    def test_cmd_approve_records_hash_on_valid_artifact(self):
        """cmd_approve records SHA256 hash of valid approved artifacts"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            orchestrator_root = '.test_runs'
            run_id = 'run-002'
            (tmp_path / orchestrator_root).mkdir()
            run_dir = tmp_path / orchestrator_root / run_id
            run_dir.mkdir(parents=True)

            # Create valid artifact
            outputs_dir = tmp_path / 'outputs'
            outputs_dir.mkdir()
            source = tmp_path / 'source.md'
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            valid_output = outputs_dir / 'us.md'
            valid_output.write_text("---\ntype: US\nstatus: draft\nx-condition: clean\nsources:\n  - resource: source.md\n---\n# OK")

            spec = {
                'orchestrator_root': orchestrator_root,
                'tasks': {'T-002': {'outputs': [{'path': 'outputs/us.md', 'type': 'US'}]}}
            }

            plan = {
                'tasks': [{'id': 'T-002', 'gate': 'G-001', 'outputs': [{'path': 'outputs/us.md', 'type': 'US'}]}],
                'gates': [{'id': 'G-001', 'status': 'READY', 'requires': [], 'after': []}]
            }

            ledger = {'tasks': {'T-002': {'status': 'DONE', 'evidence': []}}, 'history': []}
            gates_data = {'G-001': {'status': 'READY', 'proposal': None, 'decision': None, 'artifacts': []}}

            with open(run_dir / 'run.yaml', 'w') as f: yaml.dump({'status': 'IN_PROGRESS'}, f)
            with open(run_dir / 'plan.yaml', 'w') as f: yaml.dump(plan, f)
            with open(run_dir / 'ledger.yaml', 'w') as f: yaml.dump(ledger, f)
            with open(run_dir / 'gates.yaml', 'w') as f: yaml.dump(gates_data, f)

            r = Run(str(tmp_path), run_id, spec).open()

            class Args:
                gate = 'G-001'
                evidence = 'approval-reason'
                actor = 'human:test'

            old_stdout = sys.stdout
            sys.stdout = StringIO()
            try:
                cmd_approve(r, Args())
                self.assertEqual(r.gates['G-001']['status'], 'APPROVED')
                self.assertTrue(len(r.gates['G-001']['artifacts']) > 0)
                artifact = r.gates['G-001']['artifacts'][0]
                self.assertIn('sha256', artifact)
                self.assertEqual(len(artifact['sha256']), 64)
            finally:
                sys.stdout = old_stdout


class TestCmdCheckCIBehavioral(unittest.TestCase):
    """CA-03.3: cmd_check --ci detects SHA256 drift"""

    def test_cmd_check_ci_detects_drift(self):
        """cmd_check --ci detects when approved artifact is modified"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            orchestrator_root = '.test_runs'
            run_id = 'run-003'
            (tmp_path / orchestrator_root).mkdir()
            run_dir = tmp_path / orchestrator_root / run_id
            run_dir.mkdir(parents=True)

            source = tmp_path / 'source.md'
            source.write_text("---\ntype: IMD\nstatus: stable\n---\nSource.")
            artifact = tmp_path / 'artifact.md'
            artifact.write_text("---\ntype: US\nstatus: stable\nx-condition: null\nsources:\n  - resource: source.md\n---\n# Content")

            recs = okf_promote(str(tmp_path), [str(artifact)])
            original_sha = recs[0]['sha256']

            spec = {
                'orchestrator_root': orchestrator_root,
                'tasks': {}
            }

            plan = {
                'tasks': [],
                'gates': [{'id': 'G-001', 'status': 'APPROVED'}]
            }

            ledger = {'tasks': {}, 'history': []}
            gates_data = {
                'G-001': {
                    'status': 'APPROVED',
                    'artifacts': [{'path': 'artifact.md', 'sha256': original_sha}]
                }
            }

            with open(run_dir / 'run.yaml', 'w') as f: yaml.dump({'status': 'IN_PROGRESS'}, f)
            with open(run_dir / 'plan.yaml', 'w') as f: yaml.dump(plan, f)
            with open(run_dir / 'ledger.yaml', 'w') as f: yaml.dump(ledger, f)
            with open(run_dir / 'gates.yaml', 'w') as f: yaml.dump(gates_data, f)

            r = Run(str(tmp_path), run_id, spec).open()

            class Args:
                ci = True

            old_stdout = sys.stdout
            sys.stdout = StringIO()
            try:
                cmd_check(r, Args())

                # Modify artifact
                artifact.write_text("---\ntype: US\nstatus: stable\nx-condition: null\nsources:\n  - resource: source.md\n---\n# Modified")

                # Should detect drift
                with self.assertRaises(SystemExit) as ctx:
                    cmd_check(r, Args())
                self.assertEqual(ctx.exception.code, 1)
            finally:
                sys.stdout = old_stdout


if __name__ == "__main__":
    unittest.main(verbosity=2)
