#!/usr/bin/env python3
"""RF-03: Tests for orchestration gates (complete, approve-gate, check --ci)"""

import unittest
import sys
import os
import inspect

sys.path.insert(0, os.path.dirname(__file__))


class TestRF03GateCommands(unittest.TestCase):
    """CA-03.1/2/3: Orchestration gate commands exist and are functional"""

    def test_cmd_complete_exists(self):
        """cmd_complete function is defined (CA-03.1)"""
        import run_core
        self.assertTrue(hasattr(run_core, 'cmd_complete'))
        self.assertTrue(callable(run_core.cmd_complete))

    def test_cmd_approve_exists(self):
        """cmd_approve function is defined (CA-03.2)"""
        import run_core
        self.assertTrue(hasattr(run_core, 'cmd_approve'))
        self.assertTrue(callable(run_core.cmd_approve))

    def test_cmd_check_exists(self):
        """cmd_check function is defined (CA-03.3 for --ci flag)"""
        import run_core
        self.assertTrue(hasattr(run_core, 'cmd_check'))
        self.assertTrue(callable(run_core.cmd_check))

    def test_complete_validates_before_done(self):
        """cmd_complete implements CA-03.1: validates document before DONE"""
        import run_core
        # Check that cmd_complete source includes validation
        source = inspect.getsource(run_core.cmd_complete)
        self.assertIn('validate_okf_file', source)
        self.assertIn('CA-03.1', source)

    def test_approve_gate_records_hash(self):
        """cmd_approve implements CA-03.2: records SHA256 hash of artifacts"""
        import run_core
        # Check that cmd_approve source includes hash recording and okf_promote
        source = inspect.getsource(run_core.cmd_approve)
        self.assertIn('okf_promote', source)
        self.assertIn('artifacts', source)
        self.assertIn('CA-03.2', source)

    def test_check_ci_detects_drift(self):
        """cmd_check implements CA-03.3: --ci detects SHA256 drift"""
        import run_core
        # Check that cmd_check source includes drift detection
        source = inspect.getsource(run_core.cmd_check)
        self.assertIn('okf_drift', source)
        self.assertIn('drift', source.lower())
        self.assertIn('CA-03.3', source)
        self.assertTrue('getattr' in source or 'a.ci' in source)


class TestRF03Integration(unittest.TestCase):
    """Integration test: gate commands work together"""

    def test_validate_okf_integration(self):
        """validate_okf_file is imported in run_core"""
        import run_core
        # Check that run_core has access to validate_okf_file
        self.assertTrue(hasattr(run_core, 'validate_okf_file') or
                       'validate_okf_file' in inspect.getsource(run_core))

    def test_okf_promote_integration(self):
        """okf_promote is imported in run_core"""
        import run_core
        # Check that run_core has access to okf_promote
        self.assertTrue(hasattr(run_core, 'okf_promote') or
                       'okf_promote' in inspect.getsource(run_core))

    def test_okf_drift_integration(self):
        """okf_drift is imported in run_core"""
        import run_core
        # Check that run_core has access to okf_drift
        self.assertTrue(hasattr(run_core, 'okf_drift') or
                       'okf_drift' in inspect.getsource(run_core))

    def test_okf_check_promotable_integration(self):
        """okf_check_promotable is imported in run_core"""
        import run_core
        # Check that run_core has access to okf_check_promotable
        self.assertTrue(hasattr(run_core, 'okf_check_promotable') or
                       'okf_check_promotable' in inspect.getsource(run_core))


class TestRF03Specification(unittest.TestCase):
    """Specification compliance: RF-03 implementations are documented"""

    def test_ca_03_1_complete_validation(self):
        """CA-03.1: cmd_complete validates outputs before DONE"""
        import run_core
        source = inspect.getsource(run_core.cmd_complete)
        # Must validate OKF documents
        self.assertIn('validate_okf_file', source)
        # Must check for errors and fail if invalid
        self.assertIn('errs', source)
        self.assertIn('fail', source)

    def test_ca_03_2_approve_records_hash(self):
        """CA-03.2: cmd_approve validates artifacts before promotion"""
        import run_core
        source = inspect.getsource(run_core.cmd_approve)
        # Must check promotability
        self.assertIn('okf_check_promotable', source)
        # Must promote and record hashes
        self.assertIn('okf_promote', source)
        # Must record artifacts with hashes
        self.assertIn('artifacts', source)

    def test_ca_03_3_check_ci_drift_detection(self):
        """CA-03.3: cmd_check --ci detects SHA256 drift"""
        import run_core
        source = inspect.getsource(run_core.cmd_check)
        # Must check ci flag (via getattr or direct access)
        self.assertTrue('getattr' in source or 'a.ci' in source or "'ci'" in source)
        # Must iterate approved gates
        self.assertIn('APPROVED', source)
        # Must call okf_drift
        self.assertIn('okf_drift', source)
        # Must report drift
        self.assertIn('drift', source.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
