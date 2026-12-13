"""Structural validation of STD-RUN-001 operational records."""
class ContractError(ValueError):
    pass


def validate(run, plan, ledger, gates, run_id, plugin, version="1.0.0"):
    def require(condition, location, message):
        if not condition:
            raise ContractError(f"{location}: {message}")

    def mapping(value, location):
        require(isinstance(value, dict), location, "expected mapping")

    def sequence(value, location):
        require(isinstance(value, list), location, "expected list")

    for name, value in (("run.yaml", run), ("plan.yaml", plan),
                        ("ledger.yaml", ledger), ("gates.yaml", gates)):
        mapping(value, name)
    required = set("schema_version run_id plugin plugin_version pathmap_version workspace_root created_at status meta".split())
    require(required <= run.keys(), "run.yaml", "missing fields: " + ", ".join(sorted(required - run.keys())))
    require(run.keys() <= required | {"migrated_from"}, "run.yaml", "unknown fields: " + ", ".join(sorted(run.keys() - required - {"migrated_from"})))
    for name, record in (("run.yaml", run), ("plan.yaml", plan), ("ledger.yaml", ledger)):
        require(record.get("schema_version") == version, name, "unsupported schema_version")
    require(run["run_id"] == plan.get("run_id") == run_id, "run/plan", "run_id mismatch")
    require(run["plugin"] == plugin, "run.yaml", "plugin mismatch")
    require(run["status"] in ("IN_PROGRESS", "DONE"), "run.yaml.status", "invalid status")
    mapping(run["meta"], "run.yaml.meta")
    require(type(plan.get("revision")) is int and plan["revision"] >= 0, "plan.yaml.revision", "expected nonnegative integer")
    for key in ("tasks", "gates"):
        sequence(plan.get(key), "plan.yaml." + key)
        ids = []
        for item in plan[key]:
            mapping(item, "plan.yaml." + key)
            require(isinstance(item.get("id"), str) and bool(item["id"]), "plan.yaml." + key, "invalid id")
            ids.append(item["id"])
            for field in (("depends_on", "requires_gates", "outputs") if key == "tasks" else ("after", "requires")):
                sequence(item.get(field, []), "plan.yaml." + item["id"] + "." + field)
            if key == "tasks":
                require(isinstance(item.get("gate"), str), "plan.yaml." + item["id"], "missing gate")
                for output in item.get("outputs", []):
                    mapping(output, "plan.yaml.outputs")
                    require(all(isinstance(output.get(k), str) for k in ("type", "path")), "plan.yaml.outputs", "invalid output")
        require(len(ids) == len(set(ids)), "plan.yaml." + key, "duplicate ids")
        records = ledger.get("tasks") if key == "tasks" else gates
        mapping(records, "ledger.yaml.tasks" if key == "tasks" else "gates.yaml")
        require(set(ids) == set(records), key, "record ids do not match plan")
        allowed = ("PENDING", "IN_PROGRESS", "IN_REVIEW", "DONE", "BLOCKED", "FAILED", "SKIPPED") if key == "tasks" else ("PENDING", "PROPOSED", "APPROVED", "OMITTED", "REOPENED")
        for ident, record in records.items():
            mapping(record, key + "." + ident)
            require(record.get("status") in allowed, key + "." + ident, "invalid status")
            sequence(record.get("evidence" if key == "tasks" else "artifacts"), key + "." + ident)
    sequence(ledger.get("history"), "ledger.yaml.history")
