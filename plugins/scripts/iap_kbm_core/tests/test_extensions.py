import unittest
from iap_kbm_core.extensions import ValidatorRegistry, ValidationContext, ValidationIssue


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.registry = ValidatorRegistry()
        self.context = ValidationContext("G0", {"tasks": [{"id": "T01"}]}, {"sources": []})

    def test_nested_context_read_only(self):
        with self.assertRaises(TypeError):
            self.context.plan["tasks"][0]["id"] = "changed"

    def test_unknown_validator(self):
        self.assertEqual(self.registry.validate(["missing"], self.context)[0].code,
                         "unknown-validator")

    def test_failure_blocks_validation(self):
        def broken(context):
            raise RuntimeError("failure")
        self.registry.register("broken", broken)
        self.assertEqual(self.registry.validate(["broken"], self.context)[0].code,
                         "validator-failed")

    def test_duplicate_registration(self):
        self.registry.register("valid", lambda context: ())
        with self.assertRaises(ValueError):
            self.registry.register("valid", lambda context: ())

    def test_valid_result(self):
        self.registry.register("valid", lambda context: (ValidationIssue("missing", "source"),))
        self.assertEqual(self.registry.validate(["valid"], self.context)[0].code, "missing")
