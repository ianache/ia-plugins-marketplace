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
        ids = {key: "T%02d" % (i+1) for i, key in enumerate(names)}
        for i, key in enumerate(names):
            spec = self.tasks[key]
            gate = spec["gate"]
            if gate == gates[0]:
                raise ValueError("Task cannot produce entry gate")
            if gate not in gates:
                gates.append(gate)
            elif gate != gates[-1]:
                raise ValueError("Tasks for a gate must be contiguous")
            deps = spec.get("depends_on", [names[i-1]] if i else [])
            if any(dep not in names[:i] for dep in deps):
                raise ValueError("Dependencies must precede task: " + key)
            skill = spec["skill"]
            tasks.append({"id": "T%02d" % (i+1), "skill": skill,
                          "depends_on": [ids[dep] for dep in deps],
                          "requires_gates": [gates[-2]], "gate": gate,
                          "optional": spec.get("optional", False),
                          "outputs": self.outputs(skill)})
        plan = {"scenario": name, "tasks": tasks,
                "gates": [{"id": g, "title": g,
                           "after": [t["id"] for t in tasks if t["gate"] == g],
                           "requires": [gates[i-1]] if i else [],
                           "proposal": "optional"} for i, g in enumerate(gates)]}
        errors = run_core.plan_problems(plan)
        if errors:
            raise ValueError("; ".join(errors))
        return plan


def workspace_file(workspace, value):
    """Resolve an existing file without permitting workspace escape."""
    root = Path(workspace).resolve()
    path = (root / value).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Artifact outside workspace or not a file: " + str(value))
    return path


def validate_manifest(manifest, task, workspace):
    errors = []
    for key in ("producer", "inputs", "outputs", "sources", "open_questions", "gate", "status"):
        if key not in manifest:
            errors.append("Missing manifest field: " + key)
    for key in ("inputs", "outputs", "sources", "open_questions"):
        if not isinstance(manifest.get(key), list):
            errors.append("Expected list: " + key)
    if manifest.get("producer") != task["skill"]:
        errors.append("Producer mismatch")
    if manifest.get("gate") != task["gate"]:
        errors.append("Gate mismatch")
    outputs = manifest.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        return errors + ["Nonempty outputs required"]
    declared = {o["type"]: o["path"] for o in task["outputs"]}
    for output in outputs:
        value = output.get("path") if isinstance(output, dict) else output
        try:
            if not isinstance(value, str):
                raise ValueError("Invalid output path")
            path = workspace_file(workspace, value)
            typ, _ = run_core.okf_meta(path)
            if typ not in declared:
                raise ValueError("Undeclared document type: " + str(typ))
            directory = (Path(workspace).resolve() / declared[typ]).resolve()
            if not path.is_relative_to(directory):
                raise ValueError("Output outside declared document directory")
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    return errors


def promotion_owner(plan, document_type):
    """Determine ownership from the complete plan, not future manifests."""
    owners = [t["gate"] for t in plan["tasks"]
              if any(o["type"] == document_type for o in t["outputs"])]
    order = [g["id"] for g in plan["gates"]]
    return max(owners, key=order.index) if owners else None
