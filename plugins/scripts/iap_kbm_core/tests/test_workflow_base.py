import unittest
from copy import deepcopy
from jsonschema import ValidationError
from iap_kbm_core.workflow_base import WorkflowDefinition


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.data = {"schema_version": 1, "entry_gate": "G0",
                     "tasks": {"a": {"skill": "a", "gate": "G1"},
                               "b": {"skill": "b", "gate": "G2"}},
                     "scenarios": {"full": ["a", "b"], "short": ["b"]},
                     "aliases": {"default": "full"}}
        self.pathmap = {"document_types": {"ADR": "architecture/adrs/"},
                        "skill_outputs": {"a": ["ADR"], "b": ["ADR"]}}

    def test_alias_and_dependencies(self):
        plan = WorkflowDefinition(self.data, self.pathmap).build_plan("default")
        self.assertEqual(plan["tasks"][1]["depends_on"], ["T01"])
        self.assertEqual(plan["tasks"][1]["requires_gates"], ["G1"])

    def test_conditional_gate(self):
        plan = WorkflowDefinition(self.data, self.pathmap).build_plan("short")
        self.assertEqual([g["id"] for g in plan["gates"]], ["G0", "G2"])

    def test_parallel_tasks_share_gate(self):
        data = deepcopy(self.data)
        data["tasks"]["b"].update(gate="G1", depends_on=[])
        plan = WorkflowDefinition(data, self.pathmap).build_plan("full")
        self.assertEqual([t["depends_on"] for t in plan["tasks"]], [[], []])
        self.assertEqual([t["requires_gates"] for t in plan["tasks"]], [["G0"], ["G0"]])
        self.assertEqual(plan["gates"][1]["after"], ["T01", "T02"])

    def test_forward_dependency_rejected(self):
        data = deepcopy(self.data)
        data["tasks"]["a"]["depends_on"] = ["b"]
        with self.assertRaises(ValueError):
            WorkflowDefinition(data, self.pathmap)

    def test_parallel_join(self):
        data = deepcopy(self.data)
        data["tasks"]["b"].update(gate="G1", depends_on=[])
        data["tasks"]["c"] = {"skill": "a", "gate": "G2", "depends_on": ["a", "b"]}
        data["scenarios"]["full"].append("c")
        plan = WorkflowDefinition(data, self.pathmap).build_plan("full")
        self.assertEqual(plan["tasks"][2]["depends_on"], ["T01", "T02"])
        self.assertEqual(plan["tasks"][2]["requires_gates"], ["G1"])

    def test_invalid_schema(self):
        data = deepcopy(self.data)
        data["tasks"]["a"]["optional"] = "yes"
        with self.assertRaises(ValidationError):
            WorkflowDefinition(data, self.pathmap)

    def test_invalid_alias(self):
        data = deepcopy(self.data)
        data["aliases"]["default"] = "missing"
        with self.assertRaises(ValueError):
            WorkflowDefinition(data, self.pathmap)


if __name__ == "__main__":
    unittest.main()
