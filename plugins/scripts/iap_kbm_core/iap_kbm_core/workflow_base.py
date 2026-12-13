"""Declarative workflow planning on top of STD-RUN-001."""
from pathlib import Path
import yaml
import json
from jsonschema import Draft202012Validator
from . import run_core


class WorkflowDefinition:
    def __init__(self, data, pathmap):
        schema = json.loads(Path(__file__).with_name("workflow_schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(data)
        self.data = data
        self.pathmap = pathmap
        if data.get("schema_version") != 1:
            raise ValueError("Unsupported workflow schema")
        self.tasks = data["tasks"]
        self.scenarios = data["scenarios"]
        self.aliases = data.get("aliases", {})
        for alias, target in self.aliases.items():
            if alias in self.scenarios or target not in self.scenarios:
                raise ValueError("Invalid scenario alias: " + alias)
        for name in self.scenarios:
            self.build_plan(name)

    @classmethod
    def load(cls, path, pathmap):
        return cls(yaml.safe_load(Path(path).read_text(encoding="utf-8")), pathmap)

    def scenario(self, name):
        return self.aliases.get(name, name)

    def outputs(self, skill):
        return [{"type": t, "path": self.pathmap["document_types"][t]}
                for t in self.pathmap["skill_outputs"][skill]]

    def build_plan(self, name):
        name = self.scenario(name)
        names = self.scenarios[name]
        if not names or len(names) != len(set(names)):
            raise ValueError("Empty or duplicate scenario tasks")
        tasks = []
        gates = [self.data["entry_gate"]]
        for i, key in enumerate(names):
            spec = self.tasks[key]
            gate = spec["gate"]
            if gate in gates:
                raise ValueError("Duplicate gate in sequential scenario")
            skill = spec["skill"]
            tasks.append({"id": "T%02d" % (i+1), "skill": skill,
                          "depends_on": ["T%02d" % i] if i else [],
                          "requires_gates": [gates[-1]], "gate": gate,
                          "optional": spec.get("optional", False),
                          "outputs": self.outputs(skill)})
            gates.append(gate)
        plan = {"scenario": name, "tasks": tasks,
                "gates": [{"id": g, "title": g,
                           "after": [t["id"] for t in tasks if t["gate"] == g],
                           "requires": [gates[i-1]] if i else [],
                           "proposal": "optional"} for i, g in enumerate(gates)]}
        errors = run_core.plan_problems(plan)
        if errors:
            raise ValueError("; ".join(errors))
        return plan
